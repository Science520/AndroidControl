"""Leased decoder. Read only frozen token IDs, checked pixels and model files."""
from protocol3 import *
import numpy as np
def lease_check(ph,k,s):
    permit(ph)
    cfg=get(Path(os.environ['GUI_GPU_LEASE'])/'lease.json')
    assert cfg['backend']=='live' and cfg['version']==5 and not os.environ.get('SELECTIVE_FAKE_DIR')
    assert cfg['controller_sha256']==digest(D0/'private/site/experiments/gui_factory/resource_manager/v5_selective/selective.py')
    assert os.environ['GUI_GPU_LEASE_JOB']==jobname(ph,k,s)
    assert cfg['spec_sha256']==sha(json.dumps(jobs(ph,k),sort_keys=True))
    assert os.environ['CUDA_VISIBLE_DEVICES'] in [g['uuid'] for g in cfg['gpus'] if g['allowed']]
    assert digest(P/f'{cohort(ph)}.bound')==read(F/f'{cohort(ph)}_tokens.json')['binding']
    assert read(P/f'{ph}-{k}.spec')==jobs(ph,k)
    assert digest(F/'decode.py')==read(attempt_dir(ph,k)/'launch.json')['worker']
def run(ph,k,s):
    start=time.monotonic()
    lease_check(ph,k,s)
    is9=nine(ph)
    log('init',ph,s)
    import torch
    from bind import proc_load
    assert torch.cuda.device_count()==1
    torch.set_num_threads(2)
    torch.manual_seed(0)
    proc=proc_load(is9)
    kw=dict(local_files_only=True,attn_implementation='sdpa',device_map={'':'cuda:0'})
    if is9:
        from transformers import Qwen3_5ForConditionalGeneration
        model=Qwen3_5ForConditionalGeneration.from_pretrained(BASE9,dtype=torch.bfloat16,**kw)
    else:
        from transformers import Qwen2_5_VLForConditionalGeneration
        from peft import PeftModel
        base=Qwen2_5_VLForConditionalGeneration.from_pretrained(BASE,torch_dtype=torch.bfloat16,**kw)
        model=PeftModel.from_pretrained(base,adapter(ph,s),is_trainable=False)
        # Each group of seven has one identical input image. Encode once per image with
        # the unmodified single-image vision tower, then broadcast to the seven arms.
        original=base.visual.forward
        def vision(pixels,grid_thw):
            outputs=[]
            offset=0
            for i in range(0,len(grid_thw),7):
                shape=grid_thw[i:i+1]
                k=int(shape.prod())
                assert torch.equal(shape.expand(7,-1),grid_thw[i:i+7])
                block=pixels[offset:offset+7*k].view(7,k,-1)
                assert torch.equal(block,block[:1].expand_as(block))
                one=original(block[0],grid_thw=shape)
                outputs.append(one.repeat(7,1))
                offset+=7*k
            assert offset==len(pixels)
            return torch.cat(outputs)
        if ph not in PROBES:base.visual.forward=vision
    model.eval()
    torch.cuda.synchronize()
    cold=time.monotonic()-start
    log('loaded seconds',cold)
    pad=proc.tokenizer.pad_token_id
    eos=model.generation_config.eos_token_id
    ends=set(eos if isinstance(eos,list) else [eos])
    if is9:
        assert {proc.tokenizer.eos_token_id,model.config.text_config.eos_token_id}==STOP9 and pad==248044
        ends=STOP9
    items=read(P/f'{cohort(ph)}.bound')
    if ph in PROBES:
        from teacher import forward
        put(attempt_dir(ph,k)/f'{s}.load',dict(cold=cold),True)
        return forward(base,proc,items,ph,s,attempt_dir(ph,k))
    batches=groups(ph,s,items)
    dest=attempt_dir(ph,k)
    def generate(group):
        t0=time.monotonic()
        pix={}
        for x in group:
            i=x['index']
            if i not in pix:
                f=ROOT/x['cache']
                assert digest(f)==x['visual']
                pix[i]=torch.from_numpy(np.load(f,allow_pickle=False))
        width=max(x['tokens'] for x in group)
        ids=torch.tensor([[pad]*(width-x['tokens'])+x['ids'] for x in group],device='cuda')
        mask=torch.tensor([[0]*(width-x['tokens'])+[1]*x['tokens'] for x in group],device='cuda')
        batch=dict(input_ids=ids,attention_mask=mask,image_grid_thw=torch.tensor([x['grid'] for x in group],device='cuda'),
                   pixel_values=torch.cat([pix[x['index']] for x in group]).to('cuda'))
        if is9:
            # Match the image positions returned by the pinned processor, including left padding.
            mm=proc.create_mm_token_type_ids(ids.tolist())
            batch['mm_token_type_ids']=torch.tensor(mm,dtype=torch.int32,device='cuda')
            assert torch.equal(batch['mm_token_type_ids'].bool(),ids==model.config.image_token_id)
        torch.cuda.synchronize()
        begin=time.monotonic()
        out=model.generate(**batch,**DECODE,pad_token_id=pad,**({'eos_token_id':sorted(ends)} if is9 else {}))
        torch.cuda.synchronize()
        seconds=time.monotonic()-begin
        assert torch.equal(out[:,:width],ids)
        lines=[]
        for x,suffix in zip(group,out[:,width:].tolist(),strict=True):
            suffix=cut_tokens(suffix,ends,pad)
            raw=decode(proc.tokenizer,suffix,ends,is9)
            lines.append(dict(id=x['id'],seed=s,sha=x['sha'],text_hash=x['text_hash'],binding=sha(dump(x)),
                native=x['native'],raw=raw,tokens=len(suffix),suffix=suffix,batch=len(group),seconds=seconds,
                peak=torch.cuda.max_memory_allocated(),reserved=torch.cuda.max_memory_reserved()))
        total=time.monotonic()-t0
        for line in lines:line['e2e']=total
        return lines
    with torch.inference_mode():
        put(dest/f'{s}.load',dict(cold=cold),True)
        count=0
        with (dest/f'{s}.jsonl').open('x') as f:
            for q,b in enumerate(batches):
                for row in generate(b):
                    print(dump(row),file=f)
                    count+=1
                f.flush()
                if q%10==0 or q==len(batches)-1:log('rows',count,'of',sum(map(len,batches)),'peak_MiB',torch.cuda.max_memory_allocated()//1048576)
        log('complete',count)
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))

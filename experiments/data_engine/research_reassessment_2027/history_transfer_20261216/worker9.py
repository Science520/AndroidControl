"""Leased decoder. Read only frozen token IDs, checked pixels and model files."""
from design9 import *
import numpy as np
def groups(ph,s,bound):
    if ph=='dev':
        assert s==0 and len(bound)==480
        return [[x] for x in bound]
    if ph=='B9':
        assert s in (0,1,2)
        return [bound[i:i+7] for i in range(7*s,len(bound),21)]
    assert ph in ('A','B3') and s in SEEDS
    return [bound[i:i+28] for i in range(0,len(bound),28)]
def lease_check(ph,s):
    cfg=get(Path(os.environ['GUI_GPU_LEASE'])/'lease.json')
    assert cfg['backend']=='live' and cfg['version']==5 and not os.environ.get('SELECTIVE_FAKE_DIR')
    assert cfg['controller_sha256']==digest(D0/'private/site/experiments/gui_factory/resource_manager/v5_selective/selective.py')
    assert os.environ['GUI_GPU_LEASE_JOB']==f'transfer_{ph}_{s}'
    assert cfg['spec_sha256']==sha(json.dumps(spec(ph),sort_keys=True))
    assert os.environ['CUDA_VISIBLE_DEVICES'] in [g['uuid'] for g in cfg['gpus'] if g['allowed']]
    assert digest(J/f'{ph}.bound')==get(N/f'{ph}_tokens.json')['binding']
    assert get(jobfile(ph))==spec(ph)
    if ph!='A':assert get(N/'gate_A.json')['pass']
    if ph.startswith('B'):assert get(N/'gate_dev.json')['pass']
def run(ph,s):
    start=time.monotonic()
    lease_check(ph,s)
    nine=ph in ('dev','B9')
    log('init',ph,s)
    import torch
    from bind import proc_load
    assert torch.cuda.device_count()==1
    torch.set_num_threads(2)
    torch.manual_seed(0)
    proc=proc_load(nine)
    kw=dict(local_files_only=True,attn_implementation='sdpa',device_map={'':'cuda:0'})
    if nine:
        from transformers import Qwen3_5ForConditionalGeneration
        model=Qwen3_5ForConditionalGeneration.from_pretrained(BASE9,dtype=torch.bfloat16,**kw)
    else:
        from transformers import Qwen2_5_VLForConditionalGeneration
        from peft import PeftModel
        base=Qwen2_5_VLForConditionalGeneration.from_pretrained(BASE,torch_dtype=torch.bfloat16,**kw)
        model=PeftModel.from_pretrained(base,CP(s),is_trainable=False)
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
        base.visual.forward=vision
    model.eval()
    torch.cuda.synchronize()
    cold=time.monotonic()-start
    log('loaded seconds',cold)
    pad=proc.tokenizer.pad_token_id
    eos=model.generation_config.eos_token_id
    ends=set(eos if isinstance(eos,list) else [eos])
    items=get(J/f'{ph}.bound')
    batches=groups(ph,s,items)
    dest=J/ph
    def generate(group):
        t0=time.monotonic()
        pix={}
        for x in group:
            i=x['index']
            if i not in pix:
                f=J/f'cache_{ph}/{i}.npy'
                assert digest(f)==x['visual']
                pix[i]=torch.from_numpy(np.load(f,allow_pickle=False))
        width=max(x['tokens'] for x in group)
        ids=torch.tensor([[pad]*(width-x['tokens'])+x['ids'] for x in group],device='cuda')
        mask=torch.tensor([[0]*(width-x['tokens'])+[1]*x['tokens'] for x in group],device='cuda')
        batch=dict(input_ids=ids,attention_mask=mask,image_grid_thw=torch.tensor([x['grid'] for x in group],device='cuda'),
                   pixel_values=torch.cat([pix[x['index']] for x in group]).to('cuda'))
        if nine:
            # Match the image positions returned by the pinned processor, including left padding.
            mm=proc.create_mm_token_type_ids(ids.tolist())
            batch['mm_token_type_ids']=torch.tensor(mm,dtype=torch.int32,device='cuda')
            assert torch.equal(batch['mm_token_type_ids'].bool(),ids==model.config.image_token_id)
        torch.cuda.synchronize()
        begin=time.monotonic()
        out=model.generate(**batch,**DECODE,pad_token_id=pad)
        torch.cuda.synchronize()
        seconds=time.monotonic()-begin
        assert torch.equal(out[:,:width],ids)
        lines=[]
        for x,suffix in zip(group,out[:,width:].tolist(),strict=True):
            stop=next((q+1 for q,v in enumerate(suffix) if v in ends),len(suffix))
            assert all(t==pad for t in suffix[stop:])
            suffix=suffix[:stop]
            raw=proc.tokenizer.decode(suffix,skip_special_tokens=True)
            if nine:
                # Preserve any nonterminal special tokens in the candidate string.
                raw=proc.tokenizer.decode(suffix[:-1] if suffix and suffix[-1] in ends else suffix,skip_special_tokens=False)
            lines.append(dict(id=x['id'],seed=s,sha=x['sha'],text_hash=x['text_hash'],binding=sha(dump(x)),
                native=x['native'],raw=raw,tokens=len(suffix),suffix=suffix,batch=len(group),seconds=seconds,
                peak=torch.cuda.max_memory_allocated(),reserved=torch.cuda.max_memory_reserved()))
        total=time.monotonic()-t0
        for line in lines:line['e2e']=total
        return lines
    with torch.inference_mode():
        if ph=='dev':
            warm=[generate(batches[i])[0]['seconds'] for i in (0,1,4,5,8)]
            save(dest/'warm.json',dict(load_s=cold,warmup_s=warm))
            log('warmup',len(warm))
        count=0
        with (dest/f'{s}.jsonl').open('x') as f:
            for q,b in enumerate(batches):
                for row in generate(b):
                    print(dump(row),file=f)
                    count+=1
                f.flush()
                if q%10==0 or q==len(batches)-1:log('rows',count,'of',sum(map(len,batches)),'peak_MiB',torch.cuda.max_memory_allocated()//1048576)
        log('complete',count)
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]))

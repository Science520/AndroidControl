"""Only v5 may invoke this worker. There is no evaluation gold input."""
from common4 import *
import random,math
def main():
    start=time.time()
    name,job=sys.argv[1:]
    lease=Path(os.environ['GUI_GPU_LEASE'])
    m=read(lease/'lease.json')
    d=Q/name
    spec=read(Q/(name+'.spec'))
    assert m['version']==5 and m['backend']=='live' and m['controller_sha256']==digest(MAN)
    assert (d/'lease').read_text().strip()==str(lease.relative_to(ROOT) if lease.is_absolute() else lease)
    assert m['spec_sha256']==sha(json.dumps(spec,sort_keys=True))
    j,=[j for j in spec['jobs'] if j['name']==job]
    assert job==os.environ['GUI_GPU_LEASE_JOB'] and not os.getenv('SELECTIVE_FAKE_DIR')
    assert os.environ['CUDA_VISIBLE_DEVICES']==m['gpus'][j['gpu_index']]['uuid']
    z=read(d/'launch.json')
    for f,h in z['hashes'].items():assert digest(W/f)==h,f
    task=z['tasks'][job]
    s,c=task['seed'],task['c']
    import torch,numpy as np
    from transformers import Qwen2_5_VLForConditionalGeneration,AutoTokenizer,get_linear_schedule_with_warmup
    from peft import LoraConfig,get_peft_model,PeftModel,get_peft_model_state_dict,set_peft_model_state_dict
    from safetensors.torch import load_file
    assert torch.cuda.device_count()==1
    torch.set_num_threads(2);torch.cuda.set_per_process_memory_fraction(39*2**30/torch.cuda.get_device_properties(0).total_memory)
    random.seed(s);np.random.seed(s);torch.manual_seed(s);torch.cuda.manual_seed_all(s)
    base=Qwen2_5_VLForConditionalGeneration.from_pretrained(BASE,local_files_only=True,torch_dtype=torch.bfloat16,attn_implementation='sdpa',device_map={'':'cuda:0'})
    tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
    dest=d/job;dest.mkdir()
    log('loaded',job,time.time()-start)
    def pixel(folder,i,h):
        f=B4/folder/f'{i}.npy'
        assert digest(f)==h
        return torch.from_numpy(np.load(f,allow_pickle=False))
    assert task['base']=='s'
    from grammar import trie,constraint
    tree=trie(tok)
    model=PeftModel.from_pretrained(base,ROOT/task['adapter'],is_trainable=False)
    if task.get('inference'):
        model.eval();pad=tok.pad_token_id
        eos=model.generation_config.eos_token_id
        ends=set(eos if isinstance(eos,list) else [eos])
        inputs=read(B4/task['inference'])
        assert len(inputs)==task['r']
        tick=time.time()
        with (dest/'outputs').open('x') as fp,torch.inference_mode():
            for k in range(0,len(inputs),24):
                group=inputs[k:k+24];width=max(len(x['ids']) for x in group)
                pix={}
                for x in group:
                    key0=x['folder'],x['i'],x['pixels']
                    if key0 not in pix:pix[key0]=pixel(*key0)
                ids=torch.tensor([[pad]*(width-len(x['ids']))+x['ids'] for x in group],device='cuda')
                mask=torch.tensor([[0]*(width-len(x['ids']))+[1]*len(x['ids']) for x in group],device='cuda')
                grid=torch.tensor([x['grid'] for x in group],device='cuda')
                pixels=torch.cat([pix[x['folder'],x['i'],x['pixels']] for x in group]).to('cuda')
                out=model.generate(input_ids=ids,attention_mask=mask,image_grid_thw=grid,pixel_values=pixels,**DECODE,pad_token_id=pad,prefix_allowed_tokens_fn=constraint(tree,width,tok))
                assert torch.equal(out[:,:width],ids)
                for x,seq in zip(group,out[:,width:].tolist(),strict=True):
                    suffix=cut_tokens(seq,ends,pad)
                    print(dump([sha(dump(x)),suffix,tok.decode(suffix,skip_special_tokens=True)]),file=fp)
                fp.flush()
                if k%240==0:log('generated',k+len(group),len(inputs),time.time()-tick)
        put(dest/'generation.json',dict(seconds=time.time()-tick,peak=torch.cuda.max_memory_allocated(),r=len(inputs)),True)
    log('finished',time.time()-start)
if __name__=='__main__':main()

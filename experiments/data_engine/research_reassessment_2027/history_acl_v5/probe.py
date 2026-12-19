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
    model=PeftModel.from_pretrained(base,ROOT/task['adapter'],is_trainable=False)
    model.eval()
    edges=read(W/'events.json');pad=tok.pad_token_id
    inp=read(Q/task['inference'])
    mode=Path(task['inference']).name;batch=12 if mode=='patchN' else 10 if mode=='patchdev' else 16
    local=mode=='local';dev=mode=='patchdev'
    charged=0;tick=time.time()
    layers=base.model.layers
    def batch_eval(rs,right=False,site=None,layer=None,op=None,free=False):
        nonlocal charged
        grid=torch.tensor([r['grid'] for r in rs],device='cuda')
        pix={};px=[]
        for r in rs:
            key=r['folder'],r['i'],r['pixels']
            if key not in pix:pix[key]=pixel(*key)
            px.append(pix[key])
        pixels=torch.cat(px).to('cuda')
        def once(quote):
            nonlocal charged
            seq=[r['ids']+([] if free else r['branch']+([edges['quote']] if quote else [])) for r in rs]
            width=max(map(len,seq))
            idx=torch.arange(len(rs),device='cuda')
            lens=torch.tensor(list(map(len,seq)),device='cuda')
            delta=width-lens
            att=torch.arange(width,device='cuda')[None,:]
            mask=((att<lens[:,None]) if right else (att>=delta[:,None])).long()
            ids=torch.tensor([v+[pad]*(width-len(v)) if right else [pad]*(width-len(v))+v for v in seq],device='cuda')
            last=lens-1 if right else torch.full_like(lens,width-1)
            kwargs=dict(input_ids=ids,attention_mask=mask,image_grid_thw=grid,pixel_values=pixels)
            if dev and op is None:
                pos,_=base.get_rope_index(input_ids=ids,image_grid_thw=grid,attention_mask=mask)
                for i,r in enumerate(rs):
                    ps=pos[:,i,mask[i].bool()]
                    assert int((ids[i]==base.config.image_token_id).sum())==math.prod(r['grid'])//4
                    for u in range(0,len(rs)-1,2):assert rs[u]['grid']==rs[u+1]['grid']
                    if i%2:assert torch.equal(ps,prev)
                    prev=ps
                    assert bool(((ps[:,1:]-ps[:,:-1])[:,-2:]==1).all())
            hooks=[]
            if op:
                destpos=torch.tensor([r['sites'][site] for r in rs],device='cuda')+(0 if right else delta)
                assert bool((destpos<=last).all()) and len(rs)%2==0
                source=idx^1
                if op=='self':source=idx
                if op=='other':source=(idx+2)%len(rs)
                def swap(module,args,out):
                    h=out[0]
                    if h.size(1)!=width:return
                    new=h.clone()
                    new[idx,destpos]=0 if op=='zero' else h[source,destpos[source]]
                    return (new,*out[1:])
                hooks.append(layers[layer].register_forward_hook(swap))
            try:
                if free:
                    eos=base.generation_config.eos_token_id
                    ends=set(eos if type(eos)==list else [eos])
                    gen=model.generate(**kwargs,**DECODE,pad_token_id=pad)
                    charged+=len(rs)
                    return [cut_tokens(t,ends,pad) for t in gen[:,width:].tolist()]
                # Evaluate only the final hidden vector at the same vocabulary projection.
                hooks.append(base.lm_head.register_forward_pre_hook(lambda module,args:(args[0][idx,last][:,None],)))
                z=model(**kwargs,use_cache=False).logits[:,0].float().log_softmax(-1)
                charged+=2*len(rs)
                return torch.stack([z[:,edges[str(int(quote))+k]].logsumexp(1) for k in '01']+[z[:,edges['quote']]],1)
            finally:
                for handle in hooks:handle.remove()
        a=once(False)
        if free:return a
        b=once(True)
        p=torch.logaddexp(a[:,:2],a[:,2:]+b[:,:2])
        remain=1-p.exp().sum(1)
        assert torch.isfinite(p).all() and remain.min()>-1e-5
        return torch.cat([p,remain.clamp(min=0)[:,None],a[:,:2],a[:,2:].exp()],1).tolist()
    with torch.inference_mode(),(dest/'probe').open('x') as stream:
        for begin in range(0,len(inp),batch):
            group=inp[begin:begin+batch]
            results={'base':batch_eval(group)}
            if dev:
                results.update(repeat=batch_eval(group),right=batch_eval(group,True),single=[batch_eval([u])[0] for u in group])
                settings=[(str(j)+'_'+k,j,k,'cross') for j in [4,12,20,28,34] for k in ['key','kind','close','bind','branch']]
            elif local:settings=[]
            else:
                loc=read(W/'site.json')
                j=loc['layer'];k=loc['site']
                settings=[(op,j,k,op) for op in ['cross','self','other','zero']]+[('wrong',j,'wrong','cross'),('random',loc['random'],k,'cross')]
                if group[0]['meta'][1:3]==['T','click']:
                    results.update(greedy=batch_eval(group,free=True),exchange=batch_eval(group,site=k,layer=j,op='cross',free=True))
            for label,j,k,op in settings:results[label]=batch_eval(group,site=k,layer=j,op=op)
            for i,r in enumerate(group):
                print(dump([sha(dump(r)),r['meta'],{key:w[i] for key,w in results.items()}]),file=stream)
            stream.flush()
            if begin%(batch*10)==0:log('probe',begin+len(group),len(inp),charged,time.time()-tick)
    assert task['r']==charged,(task['r'],charged)
    put(dest/'generation.json',dict(seconds=time.time()-tick,peak=torch.cuda.max_memory_allocated(),r=charged),True)
if __name__=='__main__':main()

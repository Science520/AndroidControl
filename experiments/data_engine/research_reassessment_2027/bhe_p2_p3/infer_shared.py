"""Inference only, launched by a site-authorized supervisor. No references loaded."""
from grid import *
from time import perf_counter as timer
def main(path):
    start=timer()
    # Adapter to local supervisor. Site implementation and device data are private.
    from shared_control import attest, pulse, proc
    t=read(path/'task.json');z=read(path/'intent.json');card=z['card']
    assert t['run']==RUN and t['assignment']==digest(path/'assignment.json') and card==read(path/'assignment.json')
    assert z['guard']==os.getppid() and proc(os.getppid())[21]==z['ticks'] and attest(path,card,t,z)
    assert z['task']==digest(path/'task.json') and t['config']==digest(D/t['lock'])
    assert os.environ['CUDA_VISIBLE_DEVICES']==card['uuid'] and not os.getenv('SELECTIVE_FAKE_DIR')
    m=t['model'];stage=t['stage'];setup(m)
    lock=read(D/t['lock'])
    for f,h in lock['code'].items():assert digest(B/f)==h
    for f in ['models',m+'.inputs']:assert digest(D/f)==lock['inputs'][f]
    import torch,numpy as np,transformers as hf,peft
    from safetensors.torch import load_file
    from peft import PeftModel,get_peft_model_state_dict,set_peft_model_state_dict
    from render9 import DECODE,cut_tokens
    assert torch.cuda.device_count()==1
    props=torch.cuda.get_device_properties(0)
    assert 'A100' in props.name and str(props.uuid).removeprefix('GPU-')==card['uuid'][4:]
    torch.set_num_threads(1)
    torch.cuda.set_per_process_memory_fraction(t['allocator_gib']*2**30/props.total_memory)
    rec=read(D/(m+'.inputs'));data=rec['panels'];plan=plans(m,data,stage)
    manifest=read(D/'models')
    assert sha(dump(plan))==lock['schedule'][m][stage]
    imports=timer()-start
    a=timer();opts=dict(local_files_only=True,trust_remote_code=False)
    conf=hf.AutoConfig.from_pretrained(MODELS[m],**opts)
    cls=getattr(hf,conf.architectures[0])
    tok=hf.AutoProcessor.from_pretrained(MODELS[m],**opts,**(dict(min_pixels=50176,max_pixels=351232) if m in 'qt' else {})).tokenizer
    tok.padding_side='left';pad=tok.pad_token_id
    assert rec['versions']==dict(pad=pad,torch=torch.__version__,peft=peft.__version__,transformers=hf.__version__)
    base=cls.from_pretrained(MODELS[m],**opts,**{'dtype' if m in 'ge' else 'torch_dtype':torch.bfloat16},attn_implementation='sdpa',device_map={'':'cuda:0'})
    end=base.generation_config.eos_token_id
    ends=end if isinstance(end,list) else [end]
    assert base.config._attn_implementation=='sdpa' and base.dtype==torch.bfloat16
    def effective(k):
        v=getattr(base.generation_config,k)
        if v is None:
            assert m in 'ge'
            v=base.generation_config._get_default_generation_params()[k]
        return v
    assert effective('num_beams')==1 and set(ends)==set(lock['stops'][m])
    assert DECODE==dict(do_sample=False,max_new_tokens=96,use_cache=True)
    penalty=effective('repetition_penalty')
    assert penalty==(1.05 if m=='q' else 1.)
    def checked(s,arm):
        entry=manifest[m+str(s)+arm];p=A/entry['folder']
        assert digest(p/'adapter_config.json')==entry['config'] and digest(p/'adapter_model.safetensors')==entry['weight']
        return p
    model=PeftModel.from_pretrained(base,str(checked(t['seeds'][0],'S')),is_trainable=False).eval()
    torch.cuda.synchronize()
    load=timer()-a;switches=[]
    def select(s,arm,initial=False):
        a=timer();p=checked(s,arm)
        saved=load_file(str(p/'adapter_model.safetensors'))
        if not initial:set_peft_model_state_dict(model,saved)
        current=get_peft_model_state_dict(model)
        assert current.keys()==saved.keys() and all(torch.equal(v.cpu(),saved[k]) for k,v in current.items())
        assert not model.training and not any(v.requires_grad for v in model.parameters())
        assert model.active_adapter=='default' and not any(getattr(x,'merged',False) for x in model.modules())
        switches.append(dict(seed=s,arm=arm,tensors=len(saved),seconds=timer()-a))
    for n,arm in enumerate('SZS'):select(t['seeds'][0],arm,n==0)
    log('verified S-Z-S',m,round(load,2))
    a=timer();cache={}
    for b in plan:
        p=b['panel']
        for i in b['ix']:
            if (p,i) in cache:continue
            f=D/m/(p+str(i)+'.npz')
            assert digest(f)==data[p][i]['file']
            with np.load(f,allow_pickle=False) as pack:
                cache[p,i]={k:torch.from_numpy(v) for k,v in pack.items()}
    io=timer()-a
    put(path/'init.json',dict(imports_s=imports,load_s=load,pixel_read_s=io,penalty=penalty,ends=ends,switch_test=switches[:3]))
    def assemble(p,ix,h,w):
        xs=[data[p][i]['inputs'][h] for i in ix]
        left=[w-len(x['ids']) for x in xs]
        assert min(left)>=0 and w+96<=2048
        masks=[[0]*d+[1]*(w-d) for d in left]
        tensors=dict(input_ids=[[pad]*d+x['ids'] for x,d in zip(xs,left)],attention_mask=masks)
        for k in xs[0]['extras']:tensors[k]=[[0]*d+x['extras'][k] for x,d in zip(xs,left)]
        for i,(x,d) in enumerate(zip(xs,left)):
            assert tensors['input_ids'][i][d:]==x['ids']
            for k in x['extras']:assert len(tensors[k][i])==w
        inputs={k:torch.tensor(v,device='cuda') for k,v in tensors.items()}
        for k in cache[p,ix[0]]:
            v=torch.cat([cache[p,i][k] for i in ix])
            inputs[k]=v.to('cuda',dtype=torch.bfloat16 if v.is_floating_point() else v.dtype)
        if m in 'qt' and stage=='smoke':
            ids,mask,g=map(inputs.get,['input_ids','attention_mask','image_grid_thw'])
            pos,delta=base.get_rope_index(ids,g,attention_mask=mask)
            for j,d in enumerate(left):
                y,diff=base.get_rope_index(ids[j:j+1,d:],g[j:j+1],attention_mask=mask[j:j+1,d:])
                assert torch.equal(pos[:,j,d:],y[:,0]) and delta[j].item()+d==diff.item()
        return inputs
    # Time first forward separately using the native CUDA stream.
    def predict(batch):
        ev=[torch.cuda.Event(enable_timing=True) for _ in range(2)]
        seen=[]
        def first(*args):
            if not seen:ev[1].record();seen.append(1)
        hook=base.register_forward_hook(first)
        torch.cuda.synchronize();a=timer();ev[0].record()
        out=model.generate(**batch,**DECODE,num_beams=1,pad_token_id=pad,eos_token_id=ends)
        torch.cuda.synchronize();gen=timer()-a
        hook.remove();assert seen
        pref=ev[0].elapsed_time(ev[1])/1000
        ids=batch['input_ids'];width=ids.shape[1]
        assert torch.equal(out[:,:width],ids) and 0<out.shape[1]-width<=96
        suffixes=[cut_tokens(seq,set(ends),pad) for seq in out[:,width:].tolist()]
        return suffixes,gen,pref
    with torch.inference_mode():
        for s in t['seeds']:
            torch.manual_seed(s);np.random.seed(s);last=None
            dest=D/stage/(m+str(s));dest.mkdir(parents=True,exist_ok=True)
            for j,(name,arm,n,h) in enumerate(expected(m,s,plan,stage)):
                b=plan[n];p=b['panel'];ix=b['ix'];w=b['width']
                file=dest/(name+'.json')
                sig=sha(dump([t['config'],name,arm,h,b,manifest[m+str(s)+arm]['weight']]))
                if file.exists():
                    r=read(file);assert r['sig']==sig and r['hash']==sha(dump(r['rows']))
                    continue
                pulse(path,z)
                if arm!=last:select(s,arm);last=arm
                a=timer();epoch=time.time();torch.cuda.reset_peak_memory_stats()
                pack=assemble(p,ix,h,w)
                suffixes,gen,pref=predict(pack)
                result=[];solo=None
                if stage=='smoke' and j in (0,7):
                    solo=predict(assemble(p,ix[:1],h,len(data[p][ix[0]]['inputs'][h]['ids'])))[0][0]
                for i,suffix in zip(ix,suffixes,strict=True):
                    cap=suffix[-1] not in ends
                    text=tok.decode(suffix,skip_special_tokens=True) if m=='q' else tok.decode(suffix if cap else suffix[:-1],skip_special_tokens=False,clean_up_tokenization_spaces=False)
                    result.append(dict(i=i,ids=suffix,text=text,cap=cap))
                record=dict(sig=sig,rows=result,hash=sha(dump(result)),panel=p,block=b['block'],width=w,cell=h,arm=arm,seed=s,model=m,
                    start=epoch,attempt=path.name,elapsed_s=timer()-a,gen_s=gen,prefill_s=pref,solo=solo,
                    allocated=torch.cuda.max_memory_allocated(),reserved=torch.cuda.max_memory_reserved())
                put(file,dump(record))
                if j%20==0:
                    log(m,s,j,round(gen,3))
                    put(path/'progress',dict(time=stamp(),s=s,j=j),True)
                del pack
                # Yield between batches on a shared device. This is a wall-time duty target.
                time.sleep(record['elapsed_s']*(1/t['duty']-1))
    put(path/'done.json',dict(switches=switches,total_s=timer()-start,finish=time.time()))
    log('finished',stage,t['seeds'])
if __name__=='__main__':main(Path(sys.argv[1]))

"""Persistent inference only. No references, scoring or outcome inspection."""
from core import *
from devices import holder,proc
from time import perf_counter as timer
def main(path):
    start=timer()
    t=read(path/'task.json');z=read(path/'intent.json');card=z['card']
    assert t['run']==RUN and t['assignment']==digest(D/'assignment.json') and card==read(D/'assignment.json')[t['gpu']]
    assert z['guard']==os.getppid() and proc(os.getppid())[21]==z['ticks'] and holder(card)=='T'
    assert z['task']==digest(path/'task.json') and t['config']==digest(O/'freeze.json')
    assert os.environ['CUDA_VISIBLE_DEVICES']==card['uuid'] and not os.getenv('SELECTIVE_FAKE_DIR')
    for f,h in read(O/'freeze.json')['code'].items():assert digest(B/f)==h
    assert digest(Q/'b.eval')==read(O/'audit.json')['anchors']['private/b.eval']
    import torch,numpy as np
    from safetensors.torch import load_file
    from transformers import Qwen2_5_VLForConditionalGeneration,AutoTokenizer
    from peft import PeftModel,get_peft_model_state_dict,set_peft_model_state_dict
    from render9 import CELLS,KEYS,DECODE,cut_tokens
    from grammar9 import Open
    assert torch.cuda.device_count()==1
    props=torch.cuda.get_device_properties(0)
    assert 'A100' in props.name and str(props.uuid).removeprefix('GPU-')==card['uuid'][4:],str(props.uuid)
    torch.set_num_threads(2)
    torch.cuda.set_per_process_memory_fraction(39*2**30/props.total_memory)
    stage=t['stage'];bs=t['batch']
    eps=subset(stage)
    pins=read(D/'source_hashes.json')
    for f in [V/'grammar9.py',V/'render9.py',BASE/'generation_config.json',BASE/'tokenizer.json']:
        assert digest(f)==pins[str(f.relative_to(A))]
    tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
    pad=tok.pad_token_id
    imports=timer()-start
    a=timer()
    base=Qwen2_5_VLForConditionalGeneration.from_pretrained(BASE,local_files_only=True,torch_dtype=torch.bfloat16,attn_implementation='sdpa',device_map={'':'cuda:0'},use_safetensors=True)
    assert base.config._attn_implementation=='sdpa' and base.dtype==torch.bfloat16
    assert set(base.generation_config.eos_token_id)==ENDS and base.generation_config.num_beams==1 and pad==151643
    manifest={(x['seed'],x['arm']):x for x in read(O/'adapters.json')}
    def checked(s,arm):
        p=adapter(s,arm);entry=manifest[s,arm]
        assert digest(p/'adapter_config.json')==entry['config'] and digest(p/'adapter_model.safetensors')==entry['weight']
        return p
    model=PeftModel.from_pretrained(base,str(checked(t['seeds'][0],'S')),is_trainable=False).eval()
    torch.cuda.synchronize()
    load=timer()-a
    switches=[]
    def select(s,arm,initial=False):
        a=timer();p=checked(s,arm)
        saved=load_file(str(p/'adapter_model.safetensors'))
        if not initial:set_peft_model_state_dict(model,saved)
        current=get_peft_model_state_dict(model)
        assert current.keys()==saved.keys() and all(torch.equal(v.cpu(),saved[k]) for k,v in current.items())
        assert not model.training and not any(v.requires_grad for v in model.parameters())
        assert model.active_adapter=='default' and not any(getattr(m,'merged',False) for m in model.modules())
        switches.append(dict(seed=s,arm=arm,weight=manifest[s,arm]['weight'],tensors=len(saved),seconds=timer()-a))
    for n,arm in enumerate('SZS'):select(t['seeds'][0],arm,n==0)
    log('verified S-Z-S, base and GPU',card['index'],round(load,2))
    a=timer();grammar=Open(tok);cold=timer()-a
    a=timer();cache={}
    for _,x in eps:
        i=x['i']
        if i not in cache:
            f=Q/'Q2'/f'{i}.npy'
            assert digest(f)==x['pixels']
            cache[i]=torch.from_numpy(np.load(f,allow_pickle=False))
    io=timer()-a
    put(path/'init.json',dict(imports_s=imports,load_s=load,cold_grammar_s=cold,pixel_read_s=io,device=card['device'],switch_test=switches[:3],batch=bs,compile=False))
    log('ready',len(eps),'rows',len(cache),'pixel arrays')
    with torch.inference_mode():
        for s in t['seeds']:
            torch.manual_seed(s);np.random.seed(s)
            last=None
            for condition in orders(s):
                arm,mode=condition
                if arm!=last:select(s,arm);last=arm
                dest=D/stage/str(s)/condition
                dest.mkdir(parents=True,exist_ok=True)
                files=sorted(dest.glob('*.json'))
                for n,p in enumerate(files):
                    b=read(p)
                    assert p.name==f'{n:04}.json' and b['config']==t['config'] and b['device']==card['uuid'] and b['batch']==n
                    assert (b['seed'],b['arm'],b['mode'],b['stage'])==(s,arm,mode,stage)
                    assert [r['sig'] for r in b['rows']]==[sha(dump(x)) for _,x in eps[n*bs:(n+1)*bs]]
                log('begin',s,condition,'prior batches',len(files))
                for n,k in enumerate(range(0,len(eps),bs)):
                    if n<len(files):continue
                    a=timer()
                    batch=eps[k:k+bs];group=[x for _,x in batch];width=max(len(x['ids']) for x in group)
                    ids=torch.tensor([[pad]*(width-len(x['ids']))+x['ids'] for x in group],device='cuda')
                    mask=torch.tensor([[0]*(width-len(x['ids']))+[1]*len(x['ids']) for x in group],device='cuda')
                    grid=torch.tensor([x['grid'] for x in group],device='cuda')
                    pixels=torch.cat([cache[x['i']] for x in group]).to('cuda')
                    keys=[KEYS[CELLS[x['cell']][2]] for x in group]
                    calls=[0]*len(group);kw={};mask_time=0.
                    if mode=='G':
                        fn=grammar.mask(keys,width)
                        def counted(i,row):
                            nonlocal mask_time
                            tic=timer();calls[i]+=1
                            result=fn(i,row)
                            mask_time+=timer()-tic
                            return result
                        kw['prefix_allowed_tokens_fn']=counted
                    torch.cuda.synchronize()
                    torch.cuda.reset_peak_memory_stats()
                    begin=timer()
                    result=model.generate(**kw,input_ids=ids,attention_mask=mask,image_grid_thw=grid,pixel_values=pixels,**DECODE,num_beams=1,pad_token_id=pad)
                    torch.cuda.synchronize()
                    gen=timer()-begin
                    assert torch.equal(result[:,:width],ids)
                    assert all(c==(result.shape[1]-width if mode=='G' else 0) for c in calls)
                    rows=[]
                    for (j,x),seq,c in zip(batch,result[:,width:].tolist(),calls,strict=True):
                        suffix=cut_tokens(seq,ENDS,pad)
                        text=tok.decode(suffix,skip_special_tokens=True)
                        rows.append(dict(sig=sha(dump(x)),screen=x['sha'],i=x['i'],index=j,cell=x['cell'],ids=suffix,text=text,eos=suffix[-1] in ENDS,cap=suffix[-1] not in ENDS,hash=sha(dump([suffix,text])),callbacks=c))
                    record=dict(stage=stage,seed=s,arm=arm,mode=mode,device=card['uuid'],run=RUN,attempt=path.name,batch=n,width=width,rows=rows,
                        config=t['config'],weight=manifest[s,arm]['weight'],warm=n>=len(files)+2,generated=sum(len(r['ids']) for r in rows),
                        prep_s=begin-a,generate_s=gen,mask_s=mask_time,allocated=torch.cuda.max_memory_allocated(),reserved=torch.cuda.max_memory_reserved(),elapsed_s=timer()-a)
                    put(dest/f'{n:04}.json',record)
                    del result,ids,mask,grid,pixels
                    if n%25==0 or k+bs>=len(eps):log('batch',s,condition,n+1,'seconds',round(gen,3),'generated',record['generated'])
    put(path/'done.json',dict(switches=switches,total_s=timer()-start,cache=list(grammar.next.cache_info())))
    log('finished',stage,t['seeds'])
if __name__=='__main__':main(Path(sys.argv[1]))

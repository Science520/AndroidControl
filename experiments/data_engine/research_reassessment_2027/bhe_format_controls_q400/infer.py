"""Persistent inference only. No references, scoring or outcome inspection."""
from study import *

from time import perf_counter as timer
def main(path):
    start=timer()
    t=read(path/'task.json');z=read(path/'intent.json');card=z['card']
    assert t['run']==RUN and t['assignment']==digest(D/'assignment.json') and card==read(D/'assignment.json')[t['gpu']]
    from control import suspended,proc
    assert z['guard']==os.getppid() and proc(os.getppid())[21]==z['ticks'] and suspended(card)
    assert z['task']==digest(path/'task.json') and t['config']==digest(D/'freeze.json')
    assert os.environ['CUDA_VISIBLE_DEVICES']==card['uuid'] and not os.getenv('SELECTIVE_FAKE_DIR')
    for f,h in read(D/'freeze.json')['code'].items():assert digest(B/f)==h
    assert digest(D/'inputs.json')==read(D/'freeze.json')['inputs']['inputs.json']
    for f,h in read(D/'freeze.json')['inputs'].items():assert digest(D/f)==h
    import torch,numpy as np
    from safetensors.torch import load_file
    from transformers import Qwen2_5_VLForConditionalGeneration,AutoTokenizer
    from peft import PeftModel,get_peft_model_state_dict,set_peft_model_state_dict
    from render9 import CELLS,KEYS,DECODE,cut_tokens
    assert torch.cuda.device_count()==1
    props=torch.cuda.get_device_properties(0)
    assert 'A100' in props.name and str(props.uuid).removeprefix('GPU-')==card['uuid'][4:],str(props.uuid)
    torch.set_num_threads(2)
    torch.cuda.set_per_process_memory_fraction(39*2**30/props.total_memory)
    stage=t['stage'];bs=t['batch']
    data=read(D/'inputs.json');schedule=read(D/'schedule.json')
    eps=[(i,data[str(i)]['R']) for b in batches(schedule,stage,'R') for i in b['ids']]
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
    manifest={(x['seed'],x['arm']):x for x in read(D/'adapters.json')}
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
    assert base.generation_config.repetition_penalty==1.05 and DECODE==dict(do_sample=False,max_new_tokens=96,use_cache=True)
    a=timer();cache={}
    for _,x in eps:
        i=x['i']
        if i not in cache:
            f=Q/'Q2'/f'{i}.npy'
            assert digest(f)==x['pixels']
            cache[i]=torch.from_numpy(np.load(f,allow_pickle=False))
    io=timer()-a
    put(path/'init.json',dict(imports_s=imports,load_s=load,pixel_read_s=io,device=card['device'],switch_test=switches[:3],batch=bs,compile=False))
    log('ready',len(eps),'rows',len(cache),'pixel arrays')
    with torch.inference_mode():
        for s in t['seeds']:
            torch.manual_seed(s);np.random.seed(s)
            last=None
            for condition in orders(s):
                arm,mode=condition
                condition=arm+mode
                plans=batches(schedule,stage,mode)
                def items(n):return [(i,data[str(i)][mode]) for i in plans[n]['ids']]
                if arm!=last:select(s,arm);last=arm
                dest=D/stage/str(s)/condition
                dest.mkdir(parents=True,exist_ok=True)
                files=sorted(dest.glob('*.json'))
                for n,p in enumerate(files):
                    b=read(p)
                    assert p.name==f'{n:04}.json' and b['config']==t['config'] and b['device']==card['uuid'] and b['batch']==n
                    assert (b['seed'],b['arm'],b['mode'],b['stage'])==(s,arm,mode,stage)
                    assert [r['sig'] for r in b['rows']]==[sha(dump(x)) for _,x in items(n)]
                log('begin',s,condition,'prior batches',len(files))
                for n,plan in enumerate(plans):
                    if n<len(files):continue
                    a=timer();epoch=time.time()
                    batch=items(n);group=[x for _,x in batch];width=plan['width']
                    ids=torch.tensor([[pad]*(width-len(x['ids']))+x['ids'] for x in group],device='cuda')
                    mask=torch.tensor([[0]*(width-len(x['ids']))+[1]*len(x['ids']) for x in group],device='cuda')
                    grid=torch.tensor([x['grid'] for x in group],device='cuda')
                    pixels=torch.cat([cache[x['i']] for x in group]).to('cuda')
                    assert width+96<=2048 and len(group)<=bs
                    calls=[0]*len(group)
                    if stage=='smoke' or arm=='S' and s==t['seeds'][0]:
                        # Match each row's content positions to its unpadded single-image encoding.
                        pos,delta=base.get_rope_index(ids,grid,attention_mask=mask)
                        for j,x in enumerate(group):
                            m=len(x['ids'])
                            assert ids[j,-m:].tolist()==x['ids'] and mask[j].tolist()==[0]*(width-m)+[1]*m
                            solo,d=base.get_rope_index(ids[j:j+1,-m:],grid[j:j+1],attention_mask=mask[j:j+1,-m:])
                            assert torch.equal(pos[:,j,-m:],solo[:,0]) and (delta[j]+width).item()==(d[0]+m).item()
                        assert sum(len(cache[x['i']]) for x in group)==pixels.shape[0]
                    torch.cuda.synchronize()
                    torch.cuda.reset_peak_memory_stats()
                    begin=timer()
                    result=model.generate(input_ids=ids,attention_mask=mask,image_grid_thw=grid,pixel_values=pixels,**DECODE,num_beams=1,pad_token_id=pad)
                    torch.cuda.synchronize()
                    gen=timer()-begin
                    assert torch.equal(result[:,:width],ids)
                    assert 0<result.shape[1]-width<=96
                    rows=[]
                    for (j,x),seq,c in zip(batch,result[:,width:].tolist(),calls,strict=True):
                        suffix=cut_tokens(seq,ENDS,pad)
                        text=tok.decode(suffix,skip_special_tokens=True)
                        rows.append(dict(sig=sha(dump(x)),screen=x['sha'],i=x['i'],index=j,cell=x['cell'],ids=suffix,text=text,eos=suffix[-1] in ENDS,cap=suffix[-1] not in ENDS,hash=sha(dump([suffix,text])),callbacks=c))
                    record=dict(stage=stage,seed=s,arm=arm,mode=mode,device=card['uuid'],run=RUN,attempt=path.name,batch=n,width=width,rows=rows,
                        config=t['config'],weight=manifest[s,arm]['weight'],warm=n>=len(files)+2,generated=sum(len(r['ids']) for r in rows),
                        prep_s=begin-a,generate_s=gen,start=epoch,end=time.time(),allocated=torch.cuda.max_memory_allocated(),reserved=torch.cuda.max_memory_reserved(),elapsed_s=timer()-a)
                    put(dest/f'{n:04}.json',record)
                    del result,ids,mask,grid,pixels
                    if n%25==0 or n+1==len(plans):log('batch',s,condition,n+1,'seconds',round(gen,3),'generated',record['generated'])
    put(path/'done.json',dict(switches=switches,total_s=timer()-start,finish=time.time()))
    log('finished',stage,t['seeds'])
if __name__=='__main__':main(Path(sys.argv[1]))

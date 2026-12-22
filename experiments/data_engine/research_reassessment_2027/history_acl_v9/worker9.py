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
        f=(Q if folder=='Q2' else W.parent/'history_acl_v8/private' if folder=='Q' else B4)/folder/f'{i}.npy'
        assert digest(f)==h
        return torch.from_numpy(np.load(f,allow_pickle=False))
    assert task['base']=='s'
    if task.get('n'):
        model=get_peft_model(base,LoraConfig(r=8,lora_alpha=16,lora_dropout=0,target_modules=['q_proj','v_proj'],task_type='CAUSAL_LM'))
        model.config.use_cache=False
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False})
        model.train()
        opt=torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],lr=2e-4,weight_decay=.01)
        data=read(Q/f'{s}.train')
        plan=read(Q/f'{s}.plans')[str(c)]
        tech=task['n']==32
        if tech:
            plan=sorted(plan,key=lambda u:-sum(map(len,data[u[0]]['entries'][u[1]])))[:16]+sorted(plan,key=lambda u:-math.prod(data[u[0]]['grid']))[:16]
        assert len(plan)==task['n']
        steps=math.ceil(len(plan)/4)
        sched=get_linear_schedule_with_warmup(opt,40,3999)
        def fingerprint():
            z=hashlib.sha256()
            for n,t in sorted(get_peft_model_state_dict(model).items()):z.update(n.encode());z.update(t.float().detach().cpu().numpy().tobytes())
            return z.hexdigest()
        offset=0 if c=='parent' else 1500
        assert steps==1500 and len(plan)==6000
        if offset:
            cp=ROOT/task['fork']
            assert cp.name=='1500' and task['n']==6000 and steps==1500
            assert all(digest(cp/k)==h for k,h in read(cp/'manifest.json').items())
            state=torch.load(cp/'state.pt',weights_only=False,map_location='cpu')
            assert state['index']==6000 and state['step']==state['scheduler']['last_epoch']==1500
            assert state['sampler']==sha(dump(read(Q/f'{s}.plans')['full']))
            saved=load_file(cp/'adapter_model.safetensors')
            set_peft_model_state_dict(model,saved)
            assert all(torch.equal(v.cpu(),saved[k]) for k,v in get_peft_model_state_dict(model).items())
            opt.load_state_dict(state['optimizer']);sched.load_state_dict(state['scheduler'])
            assert opt.param_groups[0]['lr']==sched.get_last_lr()[0]
            random.setstate(state['python']);np.random.set_state(state['numpy']);torch.set_rng_state(state['torch']);torch.cuda.set_rng_state_all(state['cuda'])
        init=fingerprint()
        log('initial',init[:8],steps)
        tick=time.time()
        with (dest/'exposures').open('x') as ef:
            for step in range(1,steps+1):
                batch=plan[4*(step-1):4*step];losses=[]
                assert len(batch)==4
                seq=[];gs=[];px=[];lens=[]
                for i,key0 in batch:
                    x=data[i];a,b=x['entries'][key0]
                    assert 0<len(a)<len(a+b)<2048 and b[-2]==tok.eos_token_id
                    seq.append(a+b);lens.append(len(a));gs.append(x['grid'])
                    px.append(pixel('train',i,x['pixels']))
                    print(dump([step,i,key0,sha(dump(a)),sha(dump(b)),x['pixels'],len(a),len(b)]),file=ef)
                width=max(map(len,seq))
                inp=torch.tensor([v+[tok.pad_token_id]*(width-len(v)) for v in seq],device='cuda')
                mask=torch.tensor([[1]*len(v)+[0]*(width-len(v)) for v in seq],device='cuda')
                lab=inp.masked_fill((mask==0)|(torch.arange(width,device='cuda')[None,:]<torch.tensor(lens,device='cuda')[:,None]),-100)
                assert [l[l!=-100].tolist() for l in lab]==[data[i]['entries'][k][1] for i,k in batch]
                pred=model(input_ids=inp,attention_mask=mask,image_grid_thw=torch.tensor(gs,device='cuda'),pixel_values=torch.cat(px).to('cuda'),use_cache=False).logits
                ls=[torch.nn.functional.cross_entropy(pred[r,a-1:len(v)-1].float(),lab[r,a:len(v)]) for r,(v,a) in enumerate(zip(seq,lens))]
                loss=torch.stack(ls).mean()
                assert torch.isfinite(loss)
                loss.backward();losses=[float(loss.detach())]
                del pred,ls,loss
                norm=torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
                assert torch.isfinite(norm) and norm>0
                opt.step();sched.step();opt.zero_grad(set_to_none=True)
                if step%50==0 or step==steps or tech:log('rows',min(step*4,len(plan)),'of',len(plan),sum(losses)/len(losses),time.time()-tick)
                if step==steps:
                    ef.flush();cp=dest/str(offset+step)
                    model.save_pretrained(cp)
                    torch.save(dict(step=offset+step,index=(offset+step)*4,sampler=sha(dump(plan if offset else read(Q/f'{s}.plans')['full'])),optimizer=opt.state_dict(),scheduler=sched.state_dict(),python=random.getstate(),numpy=np.random.get_state(),torch=torch.get_rng_state(),cuda=torch.cuda.get_rng_state_all()),cp/'state.pt')
                    put(cp/'manifest.json',{p.name:digest(p) for p in cp.iterdir() if p.is_file()},True)
        put(dest/'fit.json',dict(trainable=sum(p.numel() for p in model.parameters() if p.requires_grad),steps=steps,init=init,last=fingerprint(),exposures=len(plan),seconds=time.time()-tick,peak=torch.cuda.max_memory_allocated()),True)
        model.gradient_checkpointing_disable();model.config.use_cache=True
    else:
        model=PeftModel.from_pretrained(base,ROOT/task['adapter'],is_trainable=False)
    if task.get('inference'):
        model.eval();pad=tok.pad_token_id
        eos=model.generation_config.eos_token_id
        ends=set(eos if isinstance(eos,list) else [eos])
        inputs=read(B4/task['inference'])
        assert len(inputs)==task['r']
        tick=time.time()
        with (dest/'outputs').open('x') as fp,torch.inference_mode():
            from grammar9 import Open
            from render9 import CELLS
            grammar=None
            for beg,end,bs in task['blocks']:
              log('batch',beg,end,bs)
              for k in range(beg,end,bs):
                group=inputs[k:k+bs];width=max(len(x['ids']) for x in group)
                pix={}
                for x in group:
                    key0=x['folder'],x['i'],x['pixels']
                    if key0 not in pix:pix[key0]=pixel(*key0)
                ids=torch.tensor([[pad]*(width-len(x['ids']))+x['ids'] for x in group],device='cuda')
                mask=torch.tensor([[0]*(width-len(x['ids']))+[1]*len(x['ids']) for x in group],device='cuda')
                grid=torch.tensor([x['grid'] for x in group],device='cuda')
                pixels=torch.cat([pix[x['folder'],x['i'],x['pixels']] for x in group]).to('cuda')
                kw={}
                if group[0]['cell'].startswith('g'):
                    if grammar is None:grammar=Open(tok)
                    keys=[KEYS[CELLS[x['cell'][1:]][2]] for x in group]
                    kw['prefix_allowed_tokens_fn']=grammar.mask(keys,width)
                out=model.generate(**kw,input_ids=ids,attention_mask=mask,image_grid_thw=grid,pixel_values=pixels,**DECODE,pad_token_id=pad)
                assert torch.equal(out[:,:width],ids)
                for x,seq in zip(group,out[:,width:].tolist(),strict=True):
                    suffix=cut_tokens(seq,ends,pad)
                    print(dump([sha(dump(x)),suffix,tok.decode(suffix,skip_special_tokens=True)]),file=fp)
                fp.flush()
                if k%240==0:log('generated',k+len(group),len(inputs),time.time()-tick)
        put(dest/'generation.json',dict(seconds=time.time()-tick,peak=torch.cuda.max_memory_allocated(),r=len(inputs)),True)
    log('finished',time.time()-start)
if __name__=='__main__':main()

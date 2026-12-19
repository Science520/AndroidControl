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
    from family import stops
    which=task['base'];path=base_path(which);root=data_path(which)
    if which=='q':
        from transformers import Qwen3_5ForConditionalGeneration as cls
    elif which=='g':
        from transformers import Gemma3ForConditionalGeneration as cls
    else:
        assert which=='t'
        cls=Qwen2_5_VLForConditionalGeneration
    kw={'dtype' if which=='q' else 'torch_dtype':torch.bfloat16}
    base=cls.from_pretrained(path,local_files_only=True,attn_implementation='sdpa',device_map={'':'cuda:0'},**kw)
    tok=AutoTokenizer.from_pretrained(path,local_files_only=True)
    ends=stops(which,tok);pad=tok.pad_token_id
    bound=read(root/'bound.json')
    assert bound['eos'] in ends and bound['pad']==pad
    def bundle(inp,mask,gs,px):
        kw=dict(input_ids=inp,attention_mask=mask,pixel_values=torch.cat(px).to('cuda'))
        if which=='g':
            kw.update(token_type_ids=(inp==262144).long())
        else:
            kw.update(image_grid_thw=torch.tensor(gs,device='cuda'))
            if which=='q':kw.update(mm_token_type_ids=(inp==248056).int())
        return kw
    dest=d/job;dest.mkdir()
    log('loaded',job,time.time()-start)
    def pixel(folder,i,h):
        f=root/folder/f'{i}.npy'
        assert digest(f)==h
        return torch.from_numpy(np.load(f,allow_pickle=False))
    names=[n for n,p in base.named_modules() if n.split('.')[-1] in ('q_proj','v_proj','in_proj_qkv') and 'vision' not in n and 'visual' not in n and isinstance(p,torch.nn.Linear)]
    assert len(names)>20
    log('language targets',len(names))
    if task.get('n'):
        model=get_peft_model(base,LoraConfig(r=8,lora_alpha=16,lora_dropout=0,target_modules=names,task_type='CAUSAL_LM'))
        model.config.use_cache=False
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False})
        model.train()
        opt=torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],lr=2e-4,weight_decay=.01)
        data=read(root/'training')
        plan=read(Q/f'{s}.plans')[str(c)]
        tech=task['n']==32
        if tech:
            plan=sorted(plan,key=lambda u:-sum(map(len,data[u[0]]['entries'][u[1]])))[:16]+sorted(plan,key=lambda u:-math.prod(data[u[0]]['grid']))[:16]
        assert len(plan)==task['n']
        steps=math.ceil(len(plan)/4)
        sched=get_linear_schedule_with_warmup(opt,max(1,round(.01*steps)),steps)
        def fingerprint():
            z=hashlib.sha256()
            for n,t in sorted(get_peft_model_state_dict(model).items()):z.update(n.encode());z.update(t.float().detach().cpu().numpy().tobytes())
            return z.hexdigest()
        init=fingerprint()
        log('initial',init[:8],steps)
        tick=time.time()
        with (dest/'exposures').open('x') as ef:
            for step in range(1,steps+1):
                batch=plan[4*(step-1):4*step];losses=[]
                assert len(batch)==4
                for sub in (batch[:2],batch[2:]):
                    seq=[];gs=[];px=[];lens=[]
                    for i,key0 in sub:
                        x=data[i];a,b=x['entries'][key0]
                        assert 0<len(a)<len(a+b)<2048 and b[-2]==bound['eos']
                        seq.append(a+b);lens.append(len(a));gs.append(x['grid'])
                        px.append(pixel('train',i,x['pixels']))
                        print(dump([step,i,key0,sha(dump(a)),sha(dump(b)),x['pixels'],len(a),len(b)]),file=ef)
                    width=max(map(len,seq))
                    inp=torch.tensor([v+[tok.pad_token_id]*(width-len(v)) for v in seq],device='cuda')
                    mask=torch.tensor([[1]*len(v)+[0]*(width-len(v)) for v in seq],device='cuda')
                    lab=inp.masked_fill((mask==0)|(torch.arange(width,device='cuda')[None,:]<torch.tensor(lens,device='cuda')[:,None]),-100)
                    assert [l[l!=-100].tolist() for l in lab]==[data[i]['entries'][k][1] for i,k in sub]
                    pred=model(**bundle(inp,mask,gs,px),use_cache=False,**(dict(labels=lab) if which=='g' else {})).logits
                    ls=[torch.nn.functional.cross_entropy(pred[r,a-1:len(v)-1].float(),lab[r,a:len(v)]) for r,(v,a) in enumerate(zip(seq,lens))]
                    loss=torch.stack(ls).mean()
                    assert torch.isfinite(loss)
                    (loss/2).backward();losses.append(float(loss.detach()))
                    del pred,ls,loss
                norm=torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
                assert torch.isfinite(norm) and norm>0
                opt.step();sched.step();opt.zero_grad(set_to_none=True)
                if step%50==0 or step==steps or tech:log('rows',min(step*4,len(plan)),'of',len(plan),sum(losses)/len(losses),time.time()-tick)
                if step%500==0 or step==steps or (tech and step==4):
                    ef.flush();cp=dest/str(step)
                    model.save_pretrained(cp)
                    torch.save(dict(step=step,index=min(step*4,len(plan)),sampler=sha(dump(plan)),optimizer=opt.state_dict(),scheduler=sched.state_dict(),python=random.getstate(),numpy=np.random.get_state(),torch=torch.get_rng_state(),cuda=torch.cuda.get_rng_state_all()),cp/'state.pt')
                    put(cp/'manifest.json',{p.name:digest(p) for p in cp.iterdir() if p.is_file()},True)
                    if tech and step==4:
                        before=fingerprint()
                        state=torch.load(cp/'state.pt',weights_only=False,map_location='cpu')
                        set_peft_model_state_dict(model,load_file(cp/'adapter_model.safetensors'))
                        opt.load_state_dict(state['optimizer']);sched.load_state_dict(state['scheduler'])
                        random.setstate(state['python']);np.random.set_state(state['numpy']);torch.set_rng_state(state['torch']);torch.cuda.set_rng_state_all(state['cuda'])
                        assert before==fingerprint() and state['index']==16
                        log('checkpoint reload passed')
        put(dest/'fit.json',dict(trainable=sum(p.numel() for p in model.parameters() if p.requires_grad),steps=steps,init=init,last=fingerprint(),exposures=len(plan),seconds=time.time()-tick,peak=torch.cuda.max_memory_allocated()),True)
        model.gradient_checkpointing_disable();model.config.use_cache=True
    else:
        model=PeftModel.from_pretrained(base,ROOT/task['adapter'],is_trainable=False)
    if task.get('inference'):
        model.eval()
        size={'q':12,'g':12,'t':16}[which]
        inputs=read(root/task['inference'])
        assert len(inputs)==task['r']
        tick=time.time()
        with (dest/'outputs').open('x') as fp,torch.inference_mode():
            for k in range(0,len(inputs),size):
                group=inputs[k:k+size];width=max(len(x['ids']) for x in group)
                pix={}
                for x in group:
                    key0=x['folder'],x['i'],x['pixels']
                    if key0 not in pix:pix[key0]=pixel(*key0)
                ids=torch.tensor([[pad]*(width-len(x['ids']))+x['ids'] for x in group],device='cuda')
                mask=torch.tensor([[0]*(width-len(x['ids']))+[1]*len(x['ids']) for x in group],device='cuda')
                kw=bundle(ids,mask,[x['grid'] for x in group],[pix[x['folder'],x['i'],x['pixels']] for x in group])
                out=model.generate(**kw,**DECODE,pad_token_id=pad,eos_token_id=ends)
                assert torch.equal(out[:,:width],ids)
                for x,seq in zip(group,out[:,width:].tolist(),strict=True):
                    suffix=cut_tokens(seq,ends,pad)
                    print(dump([sha(dump(x)),suffix,tok.decode(suffix[:-1] if which=='q' and suffix[-1] in ends else suffix,skip_special_tokens=which!='q')]),file=fp)
                fp.flush()
                if k%240==0:log('generated',k+len(group),len(inputs),time.time()-tick)
        put(dest/'generation.json',dict(seconds=time.time()-tick,peak=torch.cuda.max_memory_allocated(),r=len(inputs)),True)
    log('finished',time.time()-start)
if __name__=='__main__':main()

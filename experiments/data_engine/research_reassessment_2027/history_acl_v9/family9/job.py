"""Family pilot and paired fit entry, accessible only under an active registered lease."""
from records9 import *
from backend import Backend
import math,random
def run():
    name,job=sys.argv[1:]
    d=Q/name
    lease=Path(os.environ['GUI_GPU_LEASE'])
    m=read(lease/'lease.json')
    spec=read(Q/(name+'.spec'))
    assert m['version']==5 and m['backend']=='live' and m['controller_sha256']==digest(MAN)
    assert (d/'lease').read_text().strip()==str(lease.relative_to(ROOT) if lease.is_absolute() else lease)
    assert m['spec_sha256']==sha(json.dumps(spec,sort_keys=True))
    j,=[j for j in spec['jobs'] if j['name']==job]
    assert job==os.environ['GUI_GPU_LEASE_JOB'] and not os.getenv('SELECTIVE_FAKE_DIR')
    assert os.environ['CUDA_VISIBLE_DEVICES']==m['gpus'][j['gpu_index']]['uuid']
    z=read(d/'launch.json')
    for f,h in z['hashes'].items():assert digest(W/f)==h,f
    t=z['tasks'][job]
    seed,c,key=t['seed'],t['arm'],t['model']
    smol=key=='s'
    import torch,numpy as np
    assert torch.cuda.device_count()==1
    torch.set_num_threads(2)
    torch.cuda.set_per_process_memory_fraction(39*2**30/torch.cuda.get_device_properties(0).total_memory)
    random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);torch.cuda.manual_seed_all(seed)
    b=Backend(key,'cuda:0')
    from transformers import get_linear_schedule_with_warmup
    from peft import get_peft_model_state_dict,set_peft_model_state_dict
    from safetensors.torch import load_file
    dest=d/job
    dest.mkdir()
    opt=torch.optim.AdamW([p for p in b.model.parameters() if p.requires_grad],lr=t['lr'],weight_decay=.01)
    scheduler=get_linear_schedule_with_warmup(opt,40,3999)
    if c in ARMS:
        cp=Q/t['fork']
        assert all(digest(cp/f)==h for f,h in read(cp/'digest.json').items())
        state=torch.load(cp/'state.pt',weights_only=False,map_location='cpu')
        assert state['seed']==seed and state['model']==key and state['scheduler']['last_epoch']==1500
        params=load_file(cp/'adapter_model.safetensors')
        set_peft_model_state_dict(b.model,params)
        assert all(torch.equal(v.cpu(),params[k])for k,v in get_peft_model_state_dict(b.model).items())
        opt.load_state_dict(state['opt']);scheduler.load_state_dict(state['scheduler'])
        random.setstate(state['rng']);np.random.set_state(state['numpy'])
        torch.set_rng_state(state['torch']);torch.cuda.set_rng_state_all(state['cuda'])
    data=read(DIR/'train')
    plan=read(DIR/'pilot.plan') if c=='pilot' else read(DIR/f'{seed}.plan')['parent' if c=='parent' else 'rows']
    assert len(plan)==t['n'] and len(plan)%4==0
    def image(x):
        p=ROOT/x['path']
        assert digest(p)==x['sha']
        with Image.open(p) as im:
            assert list(im.size)==x['size']
            return im.convert('RGB')
    tick=time.monotonic()
    with (dest/'exposures').open('x') as logf:
        for step in range(len(plan)//4):
            opt.zero_grad(set_to_none=True)
            for half in (0,2):
                examples=[]
                for j in range(4*step+half,4*step+half+2):
                    text,target,x=item(data,j,plan[j],c,seed,smol)
                    examples.append((text,image(x),target))
                    print(dump([j,plan[j][0],x['sha'],sha(text),sha(target)]),file=logf)
                loss=b.loss(examples)/2
                assert torch.isfinite(loss)
                loss.backward()
            norm=torch.nn.utils.clip_grad_norm_(b.model.parameters(),1.)
            assert torch.isfinite(norm) and norm>0
            opt.step();scheduler.step()
            if step%50==49:log('trained',(step+1)*4,len(plan),time.monotonic()-tick)
    training=time.monotonic()-tick
    cp=dest/'adapter'
    b.model.save_pretrained(cp)
    if c=='parent':
        torch.save(dict(seed=seed,model=key,opt=opt.state_dict(),scheduler=scheduler.state_dict(),
                        rng=random.getstate(),numpy=np.random.get_state(),torch=torch.get_rng_state(),cuda=torch.cuda.get_rng_state_all()),cp/'state.pt')
    put(cp/'digest.json',{f.name:digest(f)for f in cp.iterdir() if f.is_file()},True)
    gen=0.
    if t['r']:
        b.model.gradient_checkpointing_disable()
        b.model.eval()
        pilot=c=='pilot'
        cases=read(DIR/('dev' if pilot else 'rep'))
        cells=PILOT if pilot else REPL
        rows=[(i,cell) for i in range(len(cases))for cell in cells]
        assert len(rows)==t['r']
        tick=time.monotonic()
        with torch.inference_mode(),(dest/'outputs').open('x') as fp:
            for k in range(0,len(rows),8):
                batch=rows[k:k+8]
                items=[(prompt(cases[i],cell,smol)[0],image(cases[i]),None) for i,cell in batch]
                inp=b.tensors(items,False)
                out=b.model.generate(**inp,**DECODE,pad_token_id=b.pad,eos_token_id=b.ends)
                width=inp['input_ids'].shape[-1]
                assert torch.equal(out[:,:width],inp['input_ids'])
                for (i,cell),seq in zip(batch,out[:,width:].tolist(),strict=True):
                    suffix=cut_tokens(seq,set(b.ends),b.pad)
                    body=suffix[:-1] if suffix[-1] in b.ends else suffix
                    text=b.p.tokenizer.decode(body,skip_special_tokens=False,clean_up_tokenization_spaces=False)
                    print(dump([i,cell,suffix,text]),file=fp)
                fp.flush()
                if k%240==0:log('generated',k+len(batch),len(rows))
        gen=time.monotonic()-tick
    put(dest/'fit.json',dict(train_s=training,gen_s=gen,n=t['n'],r=t['r'],ends=b.ends,peak=torch.cuda.max_memory_allocated()),True)
if __name__=='__main__':run()

"""CPU smoke tests on genuine adapters and scheduler plans. Never lease a GPU."""
from common4 import *
def modelcheck():
    from parse import measure
    from drift import records_of
    from transformers import Qwen2_5_VLForConditionalGeneration,get_linear_schedule_with_warmup
    from peft import LoraConfig,get_peft_model,get_peft_model_state_dict,set_peft_model_state_dict
    from safetensors.torch import load_file
    import torch
    assert not torch.cuda.is_available()
    y=dict(action='click',x=.2,y=.3)
    for k,v in KEYS.items():
        assert measure(dump(rename(y,k)),k,y,False)['Y']==1
        assert measure(dump({v:'click'}),k,y,False)['M']==1
        assert measure(dump({v:'click'}),k,y,True)['M']==0
        for f in set(KEYS.values())-{v}:
            assert measure(dump({f:'click',v:'click'}),k,y,False)['wrong']==1
            assert measure(dump({f:'click'}),k,y,False)['wrong']==1
    log('parser tested')
    cp=dict(records_of('s'))[5101,'fixed']/'1500'
    base=Qwen2_5_VLForConditionalGeneration.from_pretrained(BASE,local_files_only=True,torch_dtype=torch.bfloat16,attn_implementation='sdpa',device_map={'':'cpu'})
    model=get_peft_model(base,LoraConfig(r=8,lora_alpha=16,lora_dropout=0,target_modules=['q_proj','v_proj'],task_type='CAUSAL_LM'))
    opt=torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],lr=2e-4,weight_decay=.01)
    sched=get_linear_schedule_with_warmup(opt,40,3999)
    state=torch.load(cp/'state.pt',weights_only=False,map_location='cpu')
    saved=load_file(cp/'adapter_model.safetensors')
    set_peft_model_state_dict(model,saved)
    assert all(torch.equal(v.cpu(),saved[k]) for k,v in get_peft_model_state_dict(model).items())
    opt.load_state_dict(state['optimizer']);sched.load_state_dict(state['scheduler'])
    assert opt.param_groups[0]['lr']==sched.get_last_lr()[0]
    assert all(opt.state[p]['exp_avg'].shape==p.shape for p in opt.param_groups[0]['params'])
    log('optimizer and adapter restored',sched.last_epoch,sched.get_last_lr())
def contracts():
    from driver import batches
    import wide_dispatch as d, tempfile
    import analyze as a
    import numpy as np
    from unittest.mock import patch
    with tempfile.TemporaryDirectory(dir=Q) as tmp:
        tmp=Path(tmp)
        def fake(p,data,*args):
            if p.suffix=='.spec':
                assert len(data['jobs'])==data['max_parallel'] and all(Path(x['argv'][2]).is_file() and Path(x['argv'][0]).exists() for x in data['jobs'])
                put(tmp/p.name,data,True)
            else:
                assert p.name.startswith('dispatch.') and len(data['hashes'])>=15
        with patch.object(d,'put',fake),patch.object(d,'read',lambda p:dict(holders_ok=True,cleanup_verified=True) if p==d.status else read(p)),patch.object(d,'digest',lambda p: digest(tmp/p.name) if p.suffix=='.spec' else digest(p)):
            for ph,ps,t in batches():d.launch(ph,ps,t)
    log('all 14 specifications validated without submission')
    data={}
    for ph,ps,t in batches():
        for p in ps:
            suite=Path(p['inference']).name
            cells=matrix() if suite=='replica' else [z+h+'eb' for z in 'HT' for h in 'ake']
            if suite=='transfer':cells+=[z+h+o+t for z in 'HT' for h in 'ak' for o in 'ak' for t in 'bp']
            data[suite,p['seed'],p['c']]={c:{k:np.zeros(3,int) if k!='decl' else np.array(['click']*3) for k in a.outcomes+('decl',)} for c in cells}
    rs,ts=a.contrasts(data)
    assert len(ts)==12 and all(r['holm']==1 and r['sign']==1 for r in ts)
    log('branch and inference null fixtures passed')
if __name__=='__main__':
    if 'model' in sys.argv:modelcheck()
    else:contracts()

from parse import measure
from rescore import assess
from common4 import *
from design7 import *
def main():
    for o in 'ake':
        for x in [{'action':'click','status':'ok'},dict(action='click',x=.2,y=.4),dict(action='wait'),dict(action='back',status='ok'),dict(action='type',text='x'),{},dict(action='click',kind='click')]:
            raw=json.dumps(rename(x,o))
            for cap in (False,True):
                y=dict(action='click',x=.2,y=.4)
                r=measure(raw,o,y,cap)
                for k,v in assess(raw,o,y,not cap).items():
                    if k!='click':assert r[k]==v,(k,o)
    r=measure('{"event":"click","status":"ok"}','e',y,False)
    assert r['extra']==r['M']==r['status']==1
    print('scorer synthetic cases passed')
    import torch
    from safetensors.torch import load_file
    old=W.parent/'history_acl_v5/private'
    n=0
    for f in old.glob('sfit*-1/launch.json'):
        for j,t in read(f)['tasks'].items():
            if t['seed']<5106 or t['c']!='fixed':continue
            p=f.parent/j/'1500'
            assert all(digest(p/k)==h for k,h in read(p/'manifest.json').items())
            state=torch.load(p/'state.pt',weights_only=False,map_location='cpu')
            assert state['index']==6000 and state['step']==state['scheduler']['last_epoch']==1500
            assert state['sampler']==sha(dump(read(Q/f"{t['seed']}.plans")['full']))
            assert len(load_file(p/'adapter_model.safetensors'))==len(state['optimizer']['state'])
            n+=1
    assert n==5
    for seed in range(5106,5116):
        a=read(Q/f'{seed}.plans')
        for arm in ARMS:
            assert [(i,k[-2:]) for i,k in a[arm]]==[tuple(u) for u in a['complete']]
            for i in range(0,6000,4):
                assert sorted(k[-2:] for _,k in a[arm][i:i+4])==['aa','ak','ka','kk']
                assert sum(len(k)==3 for _,k in a[arm][i:i+4])==dict(complete=0,type=4,mixed=2)[arm]
    assert read(Q/'standard')==read(Q/'baseline')[:4464]
    print('checked five saved parents, 30 balanced forks and identical evaluation prefixes')
if __name__=='__main__':main()

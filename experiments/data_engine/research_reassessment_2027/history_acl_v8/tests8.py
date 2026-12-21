from render8 import *
from sources8 import inventory,J
from prepare8 import tok,encode
from parse import measure
from grammar8 import trie
import torch
from safetensors.torch import load_file
def check():
    assert set(TRAIN).isdisjoint(HELD)
    v=read(Q/'B')
    assert len(v)==1380 and read(Q/'BL')[:len(v)]==v
    for fn in ['B','BL','C']:
        ev=read(Q/fn);log(fn,len(ev),blocks(len(ev)))
        assert len({(x['i'],x['cell'])for x in ev})==len(ev)
        for a,b,m in blocks(len(ev)):
            assert (b-a)%m==0
            assert len({x['cell'][0]=='g' for x in ev[a:b]})==1
    sample=read(Q/'R.cases')
    for x in sample:
        for z in x['history']:
            for code in ('H','T','X','I','U','V','P','S','M'):
                orig=rename(z,'e');a=json.loads(record(z,'e',code,random.Random(777)))
                if code in ('T','M'):assert a=={'event':z['action']}
                if code in ('H','S'):assert orig==a
                if code=='P':assert a=={k:w for k,w in orig.items() if k!='y' or z['action'] not in ('click','long_press')}
                if code in 'XIUV':
                    assert all(a[k]==w for k,w in orig.items()) and len(set(a)-set(orig))==1
                    key,=set(a)-set(orig)
                    assert key in {'X':['status'],'I':TRAIN,'U':HELD,'V':[SPECIFIC[z['action']][0]]}[code]
            assert record(z,'e','F',random.Random(0))==z['action']+'()'
            assert record(z,'e','G',random.Random(0)).startswith(z['action']+'(')
    for c,spec in CELLS.items():
        k=KEYS[spec[2]]
        assert measure(json.dumps({k:'click','x':0,'y':0}),spec[2],dict(action='click',x=0,y=0),False)['Y']
        test=measure(json.dumps({k:'click','x':0,'status':'ok'}),spec[2],dict(action='back'),False)
        assert test['M'] and test['status'] and test['extra']
        assert measure('{"event":"home","event":"back"}',spec[2],dict(action='back'),False)['I']
    tree=trie(tok)
    for i in encode('{"event":"back"}'):tree=tree[i]
    assert tok.eos_token_id in tree
    cp,models,_=inventory()
    raw=read(J/'private/training')
    ban=set(HELD)|{x[0]for x in SPECIFIC.values()}
    for s,p in sorted(cp.items()):
        assert all(digest(p/f)==h for f,h in read(p/'manifest.json').items())
        state=torch.load(p/'state.pt',map_location='cpu',weights_only=False)
        assert all(k in state for k in ('python','numpy','torch','cuda'))
        assert state['index']==6000 and state['step']==state['scheduler']['last_epoch']==1500
        assert len(load_file(p/'adapter_model.safetensors'))==len(state['optimizer']['state'])
        orig=read(J/f'private/{s}.plans');plans=read(Q/f'{s}.plans');table=read(Q/f'{s}.train')
        assert state['sampler']==sha(dump(plans['full']))==sha(dump(orig['full']))
        for a in ('insertion','both','sham'):
            for j,((i,k),(ix,ky)) in enumerate(zip(plans[a],orig['complete'],strict=True)):
                assert i==ix and raw[i]['pixels']==table[i]['pixels']
                u,b=table[i]['entries'][k]
                assert b==raw[i]['entries'][ky][1] and len(u+b)<2048
                if len(k)>2:
                    text=tok.decode(u)
                    assert 'Log entries (not executable):' not in text
                    lines=text.rsplit('Previous actions:\n',1)[1].split('\nChoose the next action.',1)[0].splitlines()
                    for line in lines:
                        rec=json.loads(line.split('. ',1)[1])
                        assert not (ban&set(rec))
                if j%4==0:assert sorted(k0 for i0,k0 in orig['complete'][j:j+4])==['aa','ak','ka','kk']
        log('verified complete targets, masks, state and train-only record keys',s)
    print('PASS A3-A4')
if __name__=='__main__':check()

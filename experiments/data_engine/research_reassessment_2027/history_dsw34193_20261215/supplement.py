"""Descriptive post hoc summaries. Frozen scores remain the primary evidence."""
import sys,hashlib,json
import numpy as np
from collections import Counter
from health import j,n,read
h=n.parent/'history_resume_20261215'
sys.path.insert(0,str(h))
from score import obtain,archived_later,cases
from audit import outcomes,Paired
from protocol import save,digest
def verified(phase):
    assert read(j/(phase+'.valid'))['scored']==digest(n/f'{phase}_scores.json')
    v=cases(phase)
    return v,obtain(phase,v)
def retention(phase):
    v,raw=verified(phase)
    if phase=='pilot':
        raw.update(archived_later(v))
        pairs=[('R','U'),('R','D'),('R','N'),('U','D'),('I2','R')]
    elif phase=='full':
        vp,b=verified('pilot')
        assert [x['source_id'] for x in vp]==[x['source_id'] for x in v]
        raw.update(b)
        pairs=[('Full','R'),('Full','U')]
    elif phase=='confirm':
        pairs=[('flag','U2'),('flag','U'),('flag','D'),('flag','N')]
    z={k:outcomes(v,t) for k,t in raw.items()}
    p=Paired([x['episode_id'] for x in v])
    valid=np.array([x['step_id']>0 for x in v])
    result={}
    for after,before in pairs:
        a,x,_=z[after]
        b,y,_=z[before]
        gains=(a>b)&valid
        losses=(a<b)&valid
        both=(a*b).astype(bool)&valid
        shared_wrong=(a+b==0)&valid
        names=np.array([[i['target']['action'] for i in v]]*3)
        transitions=np.char.add(np.char.add(y,' -> '),x)
        result[f'{after}-{before}']=dict(
            both_correct=int(both.sum()),both_wrong=int(shared_wrong.sum()),
            gains=int(gains.sum()),losses=int(losses.sum()),
            fraction_of_baseline_matches_retained=float(both.sum()/(both.sum()+losses.sum())),
            gains_by_gold=dict(Counter(names[gains])),losses_by_gold=dict(Counter(names[losses])),
            gains_by_transition=dict(Counter(transitions[gains])),losses_by_transition=dict(Counter(transitions[losses])),
            type_changes=int(((x!=y)&valid).sum()),agreement_delta=p.estimate(a-b,valid))
        frozen=read(n/f'{phase}_scores.json')['groups']['interrupted']['contrasts']
        if after+'-'+before in frozen:
            assert result[f'{after}-{before}']['agreement_delta']==frozen[after+'-'+before]['accuracy']
    if phase=='full':
        den=p.means(z['Full'][0]-z['U'][0],valid)
        num=p.means(z['Full'][0]-z['R'][0],valid)
        mask=den[1]!=0
        result['fraction_of_Full_U_remaining']=dict(
            ratio=float(num[0].mean()/den[0].mean()),
            percentile_ci=np.quantile(num[1][mask]/den[1][mask],[.025,.975]).tolist(),
            draws=int(mask.sum()),nonpositive_denominators=int((den[1]<=0).sum()))
        lens=np.array([len(i['history']) for i in v])
        result['exploratory_by_prefix_length']={k:p.estimate(z['Full'][0]-z['R'][0],mask) for k,mask in [('up_to_three',lens<=3),('over_three',lens>3)]}
    save(n/f'{phase}_supplement.json',result)
    print(phase,'paired retention verified',flush=True)
if __name__=='__main__':retention(sys.argv[1])

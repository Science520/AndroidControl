"""Rejoin locked Np into the balanced control analysis for paraphrase contrasts."""
from analyze4 import *
from flow4 import stop
def repair():
    assert not stop.exists()
    d=read(Q/'complete.json')
    assert all(digest(Q/k)==v for k,v in d['metrics'].items())
    base=d['sets']['matched']['50'];para=d['sets']['Np']['50']
    ms=[]
    for i,(u,v) in enumerate(zip(base,para,strict=True)):
        assert u==f'acl4_Nb50_1_{i}.metrics.plus' and v==f'acl4_Np50_1_{i}.metrics'
        assert all(read(Q/f'{x}50-1/launch.json')['tasks'][f'acl4_{x}50_1_{i}']['seed']==4101+i for x in ['Np','Nb','matched'])
        a,b=by_id(read(Q/u)),by_id(read(Q/v))
        assert len(a)==8504 and len(b)==5620 and not a.keys()&b.keys()
        assert all(k.endswith('p') and a[j,k[:-1]+'b']['ref']==x['ref'] for (j,k),x in b.items())
        ms.append(a|b)
    log('all matched',len(ms))
    controls('linked',{50:ms})
    for p in (Q/'incident1').glob('*.csv'):assert digest(p)==digest(W/p.name)
    log('unchanged preincident CSVs')
    put(Q/'tables.ok',dict(utc=now(),repair=digest(W/'repair4.py')),True)
if __name__=='__main__':repair()

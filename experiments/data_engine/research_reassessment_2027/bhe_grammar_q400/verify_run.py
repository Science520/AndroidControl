"""Reconstruct alignment, integer effects, resampling and drift independently of the table builder."""
from core import *
import csv, itertools, statistics, subprocess
import numpy as np
import pandas as pd
from scipy.stats import t
from collections import defaultdict, Counter
def run():
    assert read(O/'coverage.json')['paired']==16000
    assert read(O/'scoring.json')['scored']==digest(D/'scored.jsonl')
    assert read(O/'scoring.json')['reference']==digest(D/'reference_F.jsonl')
    assert not subprocess.check_output(['git','diff','HEAD','--',V],cwd=A)
    for name,h in read(O/'freeze.json')['code'].items():assert digest(B/name)==h
    for stage,n in [('smoke',256),('pilot',1600),('production',64000)]:
        receipt=read(O/(stage+'.json'))
        assert digest(D/(stage+'.seal'))==receipt['seal'] and receipt['count']==n
        assert all(v['same_identity'] and v['contexts_restored'] and v['exit_code']==0 for v in receipt['receipts'])
        for p,h in read(D/(stage+'.seal')).items():assert digest(D/p)==h
        log('independent seal and receipt checks',stage,n)
    lookup=defaultdict(dict);counter=Counter()
    for line in (D/'scored.jsonl').open():
        z=json.loads(line)
        k=z['seed'],z['cell'],z['i'];cond=z['arm']+z['mode']
        assert cond not in lookup[k]
        lookup[k][cond]=z
        for metric in ('Y','A','I','W','M','filtered','extra','wrong','valid','truncated','forbidden'):
            counter[(*k[:2],cond,metric)]+=z[metric]
    assert len(lookup)==16000
    for record in lookup.values():
        assert set(record)=={'SF','SG','ZF','ZG'} and len(set(d['sig'] for d in record.values()))==1
    for r in csv.DictReader((O/'counts.csv').open()):
        for metric in r.keys()-{'seed','cell','arm','mode','n'}:
            assert counter[int(r['seed']),r['cell'],r['arm']+r['mode'],metric]==int(r[metric])
    log('validated trial alignment and all integer numerators')
    focal=pd.read_csv(O/'focal.csv').set_index(['family','estimate'])
    seeds=pd.read_csv(O/'seed_effects.csv')
    draws=pd.read_csv(O/'bootstrap_draws.csv')
    arrays=[]
    for fam,cells in FAM.items():
        a=np.zeros((2,8,400),dtype=np.int16)
        for s,c,i in itertools.product(SEEDS,cells,range(400)):
            v=lookup[s,c,i]
            dg=v['ZG']['Y']-v['SG']['Y'];df=v['ZF']['Y']-v['SF']['Y']
            a[0,s-5116,i]+=dg;a[1,s-5116,i]+=dg-df
        for k,b in zip(['delta_G','Gamma'],a):
            h=focal.loc[(fam,k)]
            nums=b.sum(axis=1).tolist()
            vals=[100*x/(400*len(cells)) for x in nums]
            target=seeds[(seeds.family==fam)&(seeds.metric=='Y')].sort_values('seed')[k]
            np.testing.assert_allclose(target,vals,atol=1e-12)
            mu=statistics.mean(vals);half=t.ppf(.975,7)*statistics.stdev(vals)/8**.5
            loo=[statistics.mean(vals[:i]+vals[i+1:]) for i in range(8)]
            flips=[abs(sum(v if (b>>j)&1 else -v for j,v in enumerate(nums)))>=abs(sum(nums)) for b in range(256)]
            np.testing.assert_allclose([mu,mu-half,mu+half,min(loo),max(loo),sum(flips)/256],[h['mean'],h.lo,h.hi,h.loo_min,h.loo_max,h.sign_flip_p],atol=1e-12)
            arrays.append((fam+'_'+k,b,len(cells)))
    rng=np.random.Generator(np.random.PCG64(20261230))
    for j in range(0,10000,100):
        sw=rng.multinomial(8,[1/8]*8,size=100)
        ew=rng.multinomial(400,[1/400]*400,size=100)
        for col,b,n in arrays:
            value=((sw@b)*ew).sum(axis=1)/(32*n)
            np.testing.assert_allclose(draws[col][j:j+100],value,atol=1e-12,rtol=1e-12)
    log('reproduced paired means, intervals, leave-one-out ranges, 256 flips and 40,000 bootstrap estimates')
    data=read(Q/'b.eval')
    selected=[j for j,x in enumerate(data) if x['folder']=='Q2' and x['cell'] in CEL]
    old_batches=defaultdict(list)
    for j in selected:
        orig=j//8*8
        old=data[orig:orig+8]
        old_batches[(data[j]['cell'],data[j]['i'])]=[max(len(x['ids']) for x in old),j-orig]
    drift=defaultdict(Counter)
    for f in read(D/'production.seal'):
        b=read(D/f)
        if b['mode']!='F':continue
        for pos,x in enumerate(b['rows']):
            z=lookup[b['seed'],x['cell'],x['i']][b['arm']+'F']
            w,j=old_batches[x['cell'],x['i']]
            k=x['cell'],b['arm'],w!=b['width'],pos!=j
            drift[k].update(n=1,changed_suffix=1-z['same_ids'],changed_text=1-z['same_text'])
    df=pd.DataFrame([dict(cell=c,arm=a,width_changed=u,slot_changed=v,**d) for (c,a,u,v),d in sorted(drift.items())])
    assert df.n.sum()==32000
    put(O/'drift.csv',df.to_csv(index=False,lineterminator='\n'))
    log('archived F comparisons by padding and position verified',int(df.changed_suffix.sum()),int(df.changed_text.sum()))
    assert not any(p.stat().st_mode & 0o077 for p in D.rglob('*') if p.is_file())
    log('PASS private permissions, v9 integrity, seals and independent estimates')
if __name__=='__main__':run()

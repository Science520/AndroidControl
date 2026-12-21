"""Recompute the audit from frozen v7 outputs without reading reviewer scripts or pickle caches."""
import json,math,csv
from pathlib import Path
import numpy as np
from scipy.stats import t
from collections import Counter,defaultdict
D=Path(__file__).resolve().parent
J=D.parent/'history_acl_v8/private'
def read(f):return json.loads(f.read_bytes())
S=list(range(5106,5116));arms=['complete','type','mixed']
H='Heeb Hkeb Heep Hkep Haab Hkab'.split()
T=['T'+c[1:] for c in H]
free={'wait','home','back'}
cases=read(J/'R.cases');gold=read(J/'R.gold')
reference=[gold[r['source_id']] for r in cases]
xy=np.array([[r.get(k,np.nan)for k in 'xy']for r in reference])
hist=[{z['action'] for z in r['history']}for r in cases]
gate=defaultdict(Counter);data={};byseed=Counter();tot=Counter()
for f in J.glob('*-1/launch.json'):
    for job,u in read(f)['tasks'].items():
        if not (u['n'] and u['r']):continue
        s,a=u['seed'],u['c']
        with (f.parent/job/'outputs').open() as fp:
            for r,l in zip(read(f.parent/job/'scores'),fp,strict=True):
                if r['panel']!='R' or r['cell'][-1] in 'qr':continue
                c,i,k=r['cell'],r['i'],r['decl']
                if k=='click' and not r['I']:
                    answer=json.loads(json.loads(l)[2])
                    r['point']=[answer['x'],answer['y']]
                data[s,a,c,i]=r
                if c[0]=='H' and k in free:
                    tot[a,'n']+=1;tot[a,'extra']+=r['extra']
                if c[0]=='T' and k in free:continue
                if c[0]=='X':byseed[a,s]+=r['status']
                g=gate[a,c[0],('unknown' if k=='-' else 'shown' if k in hist[i] else 'absent')]
                g['n']+=1
                for m in ['M','extra','status']:g[m]+=r[m]
        print('read',s,a,flush=True)
assert len(data)==30*16*277
out=['# Reanalysis of v7','All additional comparisons are exploratory. T rates condition on an argument-taking declared type. X includes all declared types. Unknown declarations are kept separate. Conditioning on a reply does not identify a causal effect.','','| Arm | Form | Declared type | Replies | Omitted | Status | Surplus |','|---|---|---|---:|---:|---:|---:|']
for (a,c,g),v in sorted(gate.items()):
    if c in 'TX':out.append(f"| {a} | {c} | {g} | {v['n']} | {v['M']} | {v['status']} | {v['extra']} |")
for a,n,e,r in zip(arms,[1751,2038,1602],[1,18,0],[(15.9,3.9),(21.5,1.8),(14.,1.8)]):
    assert (tot[a,'n'],tot[a,'extra'])==(n,e)
    for g,w in zip(['shown','absent'],r):
        v=gate[a,'X',g];assert round(100*v['status']/v['n'],1)==w,(a,g,v)
    out+=['',f"Under H the {a} arm emitted surplus fields in {e}/{n:,} argument-free declarations. X status counts out of 1,108 per seed (5106–5115) were "+', '.join(str(byseed[a,s]) for s in S)+'.']
for g,k,n in [('shown',2197,11986),('absent',15,3049)]:
    v=gate['complete','T',g];assert (v['M'],v['n'])==(k,n),v
def rate(a,C,m):
    return np.array([[np.mean([data[s,a,c,i][m]for c in C])for i in range(277)]for s in S])
def effect(a,C,m):return 100*(rate(a,C,m)-rate('complete',C,m))
def ci(x):
    y=x.mean(1);d=t.ppf(.975,9)*y.std(ddof=1)/np.sqrt(10)
    return y.mean(),y.mean()-d,y.mean()+d
dy=effect('mixed',H,'Y');dm=effect('mixed',T[2:4],'M')
rng=np.random.default_rng(20261221)
groups=read(D.parent/'history_acl_v6/private/R.groups')
for keys in [list(map(str,range(277))),[json.dumps(z[0]) for z in groups],[str(z[1]) for z in groups]]:
    labels,ix=np.unique(keys,return_inverse=True);k=len(labels);C=np.eye(k)[ix]
    for x in (dm,dy):
        sw=rng.multinomial(10,[.1]*10,20000)/10
        cw=rng.multinomial(k,[1/k]*k,20000)
        boot=np.quantile(np.einsum('bi,bi->b',sw@(x@C),cw)/(cw@C.sum(0)),[.025,.975])
assert round(boot[0],2)==-1.27 and round(ci(dy)[1],2)==-.84,boot
assert not rate('mixed',T,'M').any()
out+=['','## Precision and margin sensitivity','']
for a in ('type','mixed'):
    out.append('H agreement for '+a+' minus complete was %.2f pp [%.2f, %.2f].'%ci(effect(a,H,'Y')))
out+=['',f'Template bootstrap [{boot[0]:.3f}, {boot[1]:.3f}] pp using 20,000 crossed draws and reviewer RNG 20261221. The earlier v7 run used a different simulation seed and draw order.','','| Margin (pp) | Seed interval | Template interval |','|---:|---|---|']
for m in [-.5,-1,-1.5,-2,-3]:
    out.append(f'| {m} | {"pass" if ci(dy)[1]>m else "fail"} | {"pass" if boot[0]>m else "fail"} |')
out+=['','One-sided 95% binomial upper reference bounds with zero events use 1 − 0.05^(1/n). Shared screens, seeds and cells violate independence, so these are illustrations under hypothetical independent units.']
for n,unit in [(5540,'joint replies'),(2770,'screen-seed pairs'),(16620,'T replies'),(10,'seeds')]:
    out.append(f'- {n:,} {unit} give {100*(1-.05**(1/n)):.3f}%.')
z=Counter();rng=np.random.default_rng(0)
for s in S:
    for c in T:
        ids=[];pred=np.full((277,2),np.nan)
        for i in range(277):
            a,b,h=[data[s,u,k,i] for u,k in [('complete',c),('mixed',c),('complete','H'+c[1:])]]
            if not a['M']:continue
            z.update(n=1,agree=b['Y'],disagree=b['W'],invalid=b['I'],same=b['decl']==a['decl'],free=b['decl'] in free,ctl=h['Y'])
            if a['decl']==reference[i]['action']=='click' and 'point' in b:
                ids.append(i);pred[i]=b['point'];z['click']+=1;z['hit']+=b['Y']
                if 'point' in h:z['control']+=1;z['hith']+=h['Y'];z['hitpair']+=b['Y']
        if ids:
            for _ in range(20):
                z['shuffle']+=int((np.linalg.norm(pred[rng.permutation(ids)]-xy[ids],axis=1)<=.14).sum())
print(z)
assert [z[k]for k in 'n agree disagree invalid same free ctl click control'.split()]==[2212,628,1582,2,2014,77,674,1549,1491]
percent=[100*z['hit']/1549,5*z['shuffle']/1549,100*z['hith']/1491]
assert list(map(lambda x:round(x,1),percent))==[38.5,11.4,41.9],percent
out+=['','## Paired transitions','','Of 2,212 control omissions, mixed training gave 628 agreements, 1,582 valid disagreements and two invalid replies. 2,014 retained the declaration and 77 became argument-free. With H, the original control agreed on 674 of those 2,212.','',
'For 1,549 repaired clicks with click references, %.1f%% met the 0.14 tolerance. Shuffling predictions within each seed and cell 20 times gave %.1f%%. The H control achieved %.1f%% on the 1,491 cases where it also emitted a valid click. Restricting mixed to those same cases gives %.1f%%.'%(*percent,100*z['hitpair']/1491)]
(D/'v7_reanalysis.md').write_text('\n'.join(out)+'\n')
print('A1 passed')

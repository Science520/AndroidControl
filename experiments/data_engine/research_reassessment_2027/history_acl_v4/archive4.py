"""Historical post hoc analysis. Each bootstrap index is an episode."""
from common4 import *
import numpy as np,csv,fitz
def savecsv(name,rows):
    with (W/name).open('w') as f:
        t=csv.DictWriter(f,fieldnames=list(rows[0]));t.writeheader();t.writerows(rows)
def hist():
    estimates=[];flows=[];rates=[];curves=[]
    for c,n in [('E',490),('O',300)]:
        a=read(V/f'private/{c}.metrics')
        assert len(a)==21*n
        raw={(x['i'],x['s'],x['a']):x for x in a}
        assert len(raw)==len(a)
        def getm(arm,f):
            return np.array([[raw[i,s,arm][f] for s in SEEDS] for i in range(n)])
        tab=list(csv.DictReader((V/f'{c}_arms.csv').open()))
        for r in tab:
            for key in ['A','AV','V','VY','Y','I','W','missing','free']:
                m=getm(r['arm'],key)
                assert (m.sum() if r['policy']=='all' else m[:,SEEDS.index(int(r['policy']))].sum())==int(r[key])
            if r['policy']=='all':
                Y,W0,I=[int(r[k]) for k in 'YWI'];v=3*n-I
                rates.append(dict(dataset=c,cell=r['arm'],n=3*n,Y=Y,W=W0,I=I,valid=v,coverage=v/(3*n),conditional=Y/v))
        for r in csv.DictReader((V/f'{c}_transitions.csv').open()):
            if r['policy']!='all':continue
            m=getm(r['before'],r['source'])*getm(r['after'],r['dest'])
            assert m.sum()==int(r['n'])
            flows.append(dict(dataset=c,**r))
        y=lambda arm:getm(arm,'Y')
        diff={k:getm('T_kind',k)-getm('T',k) for k in ['Y','A','AV','VY','W','I']}
        assert np.array_equal(diff['Y'],diff['A']-diff['AV']-diff['VY'])
        assert [diff[k].sum() for k in ('A','AV','VY')]==([-3,-238,93] if c=='E' else [-16,-87,33])
        arrays={'H-T '+label:y('H'+s)-y('T'+s) for s,label in [('', 'action'),('_kind','kind'),('_event','event')]}
        arrays['interaction']=arrays['H-T action']-arrays['H-T kind']
        arrays.update(diff);arrays['H rename']=y('H_kind')-y('H')
        rng=np.random.default_rng(20261217)
        mat=np.stack([v.mean(1) for v in arrays.values()],1)*100
        draws=np.concatenate([mat[rng.integers(0,n,(250,n))].mean(1) for _ in range(80)])
        for j,(name,v) in enumerate(arrays.items()):
            lo,hi=np.quantile(draws[:,j],[.025,.975])
            estimates.append(dict(dataset=c,metric=name,n=n,est=100*v.mean(),lo=lo,hi=hi,**{f's{i}':100*u for i,u in enumerate(v.mean(0))},**{f'loo{i}':100*np.delete(v,i,1).mean() for i in range(3)}))
            if name=='interaction':print(c,name,v.sum(),100*v.mean(),lo,hi)
        for lam in np.arange(41)/20:
            v=diff['Y']-lam*diff['W']
            lo,hi=np.quantile(draws[:,list(arrays).index('Y')]-lam*draws[:,list(arrays).index('W')],[.025,.975])
            curves.append(dict(dataset=c,cost=lam,est=100*v.mean(),lo=lo,hi=hi))
    for k,a in zip(['effects','rates','flows','utility'],[estimates,rates,flows,curves]):savecsv('archived_'+k+'.csv',a)
def audit():
    hashes={}
    for l in (V/'FINAL.sha256').read_text().splitlines():
        h,f=l.split(maxsplit=1)
        assert digest(V/f)==h
        hashes[f]=h
    for r in csv.DictReader((V/'LEDGER.csv').open()):assert digest(V/r['artifact'])==r['sha256']
    for d in (V/'private').glob('*-1'):
        if not (d/'audit.json').exists():continue
        z=read(d/'audit.json')
        assert z['verified'] and z['success'] and not z['remaining']
        for f,h in read(d/'evidence.json').items():assert digest(ROOT/f)==h
    pdf='\n'.join(p.get_text() for p in fitz.open(V/'paper/main.pdf'))
    assert all(x in pdf for x in ['9.66','2.26','127','GUIOdyssey'])
    put(Q/'pdf3.txt',pdf,True)
    for d in ('history_format_v2','history_transfer_20261216','history_dsw34193_20261215','history_resume_20261215'):
        for f in (V.parent/d).glob('*.md'):hashes[d+'/'+f.name]=digest(f)
    for f in [A/'train_masked.py',V/'FINAL.sha256']:hashes[f.name]=digest(f)
    put(Q/'archivehash.json',hashes,True)
    log('audit',len(hashes))
if __name__=='__main__':hist();audit()

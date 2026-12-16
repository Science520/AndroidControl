"""Frozen paired inference. Operate on an entire verified cohort only."""
from design import *
from worker import groups
from score import align
import numpy as np
from datetime import datetime,timezone
PAIRS={'H-D':{'H':1,'D':-1},'H-R2':{'H':1,'R2':-1},'H-U2':{'H':1,'U2':-1},
       'T-D':{'T':1,'D':-1},'H-T':{'H':1,'T':-1},'H-HR':{'H':1,'HR':-1},
       'T-TR':{'T':1,'TR':-1},'interaction':{'H':1,'HR':-1,'T':-1,'TR':1}}
def gate(p,r,proof):
    checks=dict(verified=proof is True,estimate_at_least_5=p['pp']>=5,lower_positive=p['lo']>0,
                every_seed_positive=len(p['seeds'])==3 and min(p['seeds'])>0,vs_R2_lower_positive=r['lo']>0)
    return {'checks':checks,'pass':all(checks.values())}
def independent(raw,truth):
    def unique(pairs):
        if len(dict(pairs))!=len(pairs):raise ValueError
        return dict(pairs)
    try:
        v=json.loads(raw,object_pairs_hook=unique)
        if type(v)!=dict:return False,'invalid'
        k=v.get('action')
        if k in ('click','long_press'):
            assert set(v)=={'x','y','action'} and all(type(v[c]) in (int,float) and 0<=v[c]<=1 for c in 'xy')
        elif k=='scroll':assert set(v)=={'direction','action'} and v['direction'] in ('up','down','left','right')
        elif k in ('type','open_app'):
            key0='text' if k=='type' else 'app_name'
            assert set(v)=={'action',key0} and type(v[key0])==str
        else:assert k in ('wait','back','home') and len(v)==1
    except (AssertionError,TypeError,KeyError,ValueError,OverflowError,RecursionError):
        return False,'invalid'
    if k!=truth['action']:return False,k
    if k in ('click','long_press'):return math.hypot(v['x']-truth['x'],v['y']-truth['y'])<=0.14,k
    if k in ('type','open_app'):return v[key0].strip().casefold()==truth[key0].strip().casefold(),k
    return v==truth,k
def validated(ph):
    gpu=get(N/f'{ph}_gpu.json')
    assert gpu['verified'] and gpu['receipts']==len(spec(ph)['jobs']) and gpu['post_checks']==3
    c='dev' if ph=='dev' else ph[0]
    req=requests(c)
    assert req==get(J/f'{c}.req')
    bound=get(J/f'{ph}.bound')
    assert digest(J/f'{ph}.bound')==get(N/f'{ph}_tokens.json')['binding']
    dest=J/ph
    seeds=[int(z['argv'][-1]) for z in spec(ph)['jobs']]
    assert {p.stem for p in dest.glob('*.jsonl')}==set(map(str,seeds))
    allout=[]; hashes={}
    for s in seeds:
        path=dest/f'{s}.jsonl'
        hashes[str(s)]=digest(path)
        assert path.read_bytes().endswith(b'\n')
        rr=list(rows(path))
        bb=[v for batch in groups(ph,s,bound) for v in batch]
        assert len(rr)==len(bb)
        for x,b in zip(rr,bb,strict=True):
            assert (x['id'],x['native'],x['sha'],x['text_hash'],x['seed'],x['binding'])==(b['id'],b['native'],b['sha'],b['text_hash'],s,sha(dump(b)))
            assert 0<x['tokens']<=96 and x['tokens']==len(x['suffix']) and x['seconds']>0 and x['e2e']>=x['seconds']
            assert isinstance(x['raw'],str) and 0<x['peak']<=x['reserved']<=40*2**30
        if ph in ('A','B3'):align(rr,req,s)
        allout+=rr
    assert len(allout)=={'A':21000,'B3':21000,'dev':480,'B9':7000}[ph]
    q={(x['id'],x['seed'] if ph in ('A','B3') else 0,x['native']):x for x in allout}
    assert len(q)==len(allout)
    for native in ([False,True] if ph=='dev' else [False]):
        for s in (SEEDS if ph in ('A','B3') else [0]):
            for r in req:
                v=q[r['id'],s,native]
                assert v['sha']==r['sha'] and v['text_hash']==sha(r['text'])
    return q,dict(outputs=hashes,rows=len(allout),gpu=digest(N/f'{ph}_gpu.json'),binding=digest(J/f'{ph}.bound'),
                  requests=digest(J/f'{c}.req'),gold=digest(J/f'{c}.gold'),spec=digest(J/f'{ph}.spec'))
def draws(n):
    return np.random.default_rng(20261216).integers(0,n,size=(10000,n))
def estimate(x,idx):
    # Integer totals preserve equality at +5 and zero before scaling.
    ns,n=x.shape
    assert idx.shape==(10000,n)
    totals=x.sum(0)
    boot=totals[idx].sum(axis=1)
    ci=np.quantile(boot,[.025,.975])*100/(ns*n)
    return dict(pp=int(totals.sum())*100/(ns*n),lo=float(ci[0]),hi=float(ci[1]),n=n,
        seeds=[int(z)*100/n for z in x.sum(1)],wins=int((x>0).sum()),losses=int((x<0).sum()),
        ties=int((x==0).sum()),episode_wins=int((totals>0).sum()),episode_losses=int((totals<0).sum()),
        net=int(totals.sum()),draws=len(idx))
def common(ph):
    b=get(J/f'{ph}.bound')
    return np.array([all(g[u]['ids']!=g[v]['ids'] and g[u]['tokens']==g[v]['tokens'] for u,v in [(3,5),(4,6)])
        for i in range(0,len(b),7) for g in [b[i:i+7]]])
def score_all(ph,checked,idx,sub):
    q,proof=checked
    rec=get(J/f'{ph[0]}.cases')
    gold=get(J/f'{ph[0]}.gold')
    assert len(set(x['source_id'] for x in rec))==len(gold)==1000
    seeds=SEEDS if ph!='B9' else [0]
    ok={}; cells={}; second={}
    for a in ARMS:
        y=np.zeros((len(seeds),len(rec)),int)
        ty=np.empty_like(y,dtype='U12')
        for i,z in enumerate(rec):
            sid=z['source_id']
            for j,s in enumerate(seeds):
                raw=q[key(0,a,sid),s,False]['raw']
                good,t,_=classify(raw,gold[sid])
                y[j,i]=int(good)
                ty[j,i]=t
        # Rejoin from output order using independently constructed lookup by opaque ID.
        lookup={sha('0|'+a+'|'+z['source_id']):i for i,z in enumerate(rec)}
        replay=np.full_like(y,-1)
        for (opaque,s,_),out in q.items():
            if opaque in lookup:
                i=lookup[opaque]
                j=seeds.index(s)
                b,t=independent(out['raw'],gold[rec[i]['source_id']])
                assert ty[j,i]==t and replay[j,i]==-1
                replay[j,i]=int(b)
        assert np.array_equal(y,replay)
        ok[a]=y
        second[a]=replay
        cells[a]=dict(accuracy=estimate(y,idx),invalid=int((ty=='invalid').sum()),
            **{k:int((ty==t).sum()) for k,t in [('launches','open_app'),('waits','wait'),('clicks','click')]},
            **{'wrong_'+k:int(((ty==t)&(y==0)).sum()) for k,t in [('launch','open_app'),('wait','wait'),('click','click')]})
    deltas={label:sum(v*ok[k] for k,v in coeff.items()) for label,coeff in PAIRS.items()}
    effects={k:estimate(x,idx) for k,x in deltas.items()}
    # Independent paired-bootstrap recomputation of the gate comparisons via multiplicities.
    weights=np.array([np.bincount(row,minlength=1000) for row in idx],dtype=np.int32)
    for a in ['D','R2']:
        diff=second['H']-second[a]
        e=effects['H-'+a]
        assert int(diff.sum())==e['net'] and all((sum(map(int,z))/10)==val for z,val in zip(diff,e['seeds']))
        bounds=np.percentile(weights@diff.sum(0),[2.5,97.5])*100/diff.size
        assert np.array_equal(bounds,[e['lo'],e['hi']])
    subset={}
    if sub.any():
        subidx=draws(int(sub.sum()))
        subset={k:estimate(deltas[k][:,sub],subidx) for k in ('H-HR','T-TR','interaction')}
    proof.update(independent_replay=True,aligned=True)
    result=dict(phase=ph,proof=proof,cells=cells,overall=effects,subset=subset,subset_n=int(sub.sum()))
    save(N/f'{ph}_scores.json',result)
    log(ph,'verified',proof['rows'],'H-D',effects['H-D'],'H-R2',effects['H-R2'])
    return result,deltas
def seal(path,data):
    with path.open('x') as f:
        json.dump(dict(utc=datetime.now(timezone.utc).isoformat(),**data),f,indent=2,allow_nan=False)
        f.flush();os.fsync(f.fileno())
    path.chmod(0o400)
    save(N/(path.stem+'_digest.json'),dict(sha256=digest(path)))
def run(which):
    idx=draws(1000)
    if which=='A':
        z,_=score_all('A',validated('A'),idx,common('A'))
        p,r=z['overall']['H-D'],z['overall']['H-R2']
        decision=gate(p,r,z['proof']['independent_replay'])
        seal(N/'gate_A.json',dict(**decision,H_D=p,H_R2=r,proof=z['proof'],score_sha=digest(N/'A_scores.json'),freeze=digest(N/'FREEZE.sha256')))
        log('Gate A',decision)
    else:
        assert which=='B' and get(N/'gate_dev.json')['pass']
        check=[validated(ph) for ph in ('B3','B9')]
        sub=common('B3')&common('B9')
        outputs=[score_all(ph,c,idx,sub) for ph,c in zip(('B3','B9'),check)]
        delta=outputs[1][1]['H-D']-outputs[0][1]['H-D']
        b=estimate(delta,idx)
        # Only paired episodes (3B seed-averaged) are independent for this difference.
        result={'9B_minus_3B_H_D':b}
        for out,_ in outputs:
            p=out['overall']['H-D'];r=out['overall']['H-R2']
            result[out['phase']]=dict(check2=p['pp']>=5 and p['lo']>0,check4=r['lo']>0)
        seal(N/'transfer.json',result)
if __name__=='__main__':run(sys.argv[1])

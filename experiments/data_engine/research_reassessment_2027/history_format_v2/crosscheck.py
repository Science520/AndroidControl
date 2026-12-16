"""Secondary checks after the primary report is sealed. Do not alter a gate or read closed outcomes."""
from v2 import *
import csv
from stats import independent
import numpy as np
from deliver import table
def audit_development():
    assert read(P/'status.json')['state']=='DONE'
    assert digest(F/'gate_dev_v2.json')==read(F/'gate_dev_v2_digest.json')['sha256']
    details=[]
    for p in (*DEV,'V'):
        if not (F/f'{p}_result.json').exists():continue
        d=proof(p)
        cases=read(P/f'{cohort(p)}.cases')
        truth=read(P/f'{cohort(p)}.gold')
        lookup={key(0,a,v['source_id']):(v['source_id'],a) for v in cases for a in ('U2',v['policy'])}
        totals=dict(U2=0,flag=0,ref=0,click=0,named=0,launch=0)
        seen=set()
        names=['valid','invalid_json','bad_coordinate','other_schema']
        info={k:dict.fromkeys(names,0) for k in ('U2','flag')}
        for r in rows(d/'0.jsonl'):
            assert r['id'] not in seen;seen.add(r['id'])
            sid,cond=lookup[r['id']]
            tag='U2' if cond=='U2' else 'flag'
            y=truth[sid]
            valid=parse(r['raw'])
            ok,action=independent(r['raw'],y)
            totals[tag]+=int(bool(valid))
            if valid:cat='valid'
            else:
                try:o=json.loads(r['raw'])
                except ValueError:cat='invalid_json'
                else:
                    bad=type(o)==dict and o.get('action') in ('click','long_press') and any(type(o.get(k)) not in (int,float) or not 0<=o[k]<=1 for k in 'xy')
                    cat='bad_coordinate' if bad else 'other_schema'
            info[tag][cat]+=1
            if cond=='U2' and y['action']=='click':totals['ref']+=1;totals['click']+=int(ok)
            if cond=='S2' and y['action']=='open_app':totals['launch']+=1;totals['named']+=int(ok)
        decision_record=decision(p)
        assert set(lookup)==seen and all(decision_record[k]==v for k,v in totals.items())
        for tag,v in info.items():details.append(dict(phase=p,arm=tag,**v))
    table('dev_errors.csv',details)
    print('PASS independent dev error ledger, all attempted interfaces')
def audit_C():
    r=read(F/'C3_results.json')['C3']
    d=proof('C3')
    cases=read(P/'C.cases');truth=read(P/'C.gold')
    b=read(P/'C3.bound')
    assert len({x['id'] for x in b})==7000
    for i,v in enumerate(cases):
        ids={x['arm']:x['ids'] for x in b[7*i:7*i+7]}
        for a in ('H','T'):
            for k in ('event','kind'):
                assert sum(t!=s for t,s in zip(ids[a],ids[a+'_'+k],strict=True))==len(v['history'])
    a={label:np.zeros((1000,3,2),dtype=np.int32) for label in C_ARMS}
    for j,s in enumerate(SEEDS):
        byid={x['id']:x for x in rows(d/f'{s}.jsonl')}
        assert len(byid)==7000
        for i,x in enumerate(cases):
            sid=x['source_id']
            for label in C_ARMS:
                z=byid[sha('0|'+label+'|'+sid)]
                raw=z['raw']
                p=parse(raw)
                a[label][i,j]=[int(not p),int(bool(p) and T.score(p,truth[sid])[1])]
    for k,v in a.items():
        assert (v.sum((0,1))==[r['arms'][k]['I'],r['arms'][k]['Y']]).all()
    index=np.random.default_rng(20261216).choice(1000,(10000,1000),replace=True)
    def check(k,difference):
        target=r['all'][k]
        counts=difference.sum(1)
        boot=counts[index].sum(1)/30
        bounds=np.percentile(boot,[2.5,97.5])
        assert np.allclose([target['pp'],target['lo'],target['hi']],[counts.sum()/30,*bounds],rtol=0,atol=1e-9)
        assert [target['wins'],target['losses']]==[(difference>0).sum(),(difference<0).sum()]
    for alias in ['event','kind']:
        h,t='H_'+alias,'T_'+alias
        check('I_'+alias,(a['T']-a['H']+a[h]-a[t])[:,:,0])
        for k,v in [(h,'H'),(t,'T'),(t,'D')]:
            check('Y_'+k+'-'+v,(a[k]-a[v])[:,:,1])
    check('Y_H-D',(a['H']-a['D'])[:,:,1])
    assert r['matched_n']==1000 and r['matched']==r['all']
    print('PASS C3 independent rejoin, 4 token substitutions per prior record, per-arm counts, alias contrasts, matched analysis and paired bootstrap')
def main():
    assert read(P/'status.json')['state']=='DONE'
    assert read(P/'status.json')['cleanup_verified'] and read(P/'status.json')['active_leases']==0
    assert all(digest(ROOT/k)==h for k,h in read(F/'freeze-v2.json').items())
    assert all(read(d)['verified'] and not read(d)['outstanding_suspensions'] for d in P.glob('*-*/end.json'))
    assert read(F/'gate_dev_v2.json')['pass'] or not any((P/(p+'.verified')).exists() for p in ('V','B3','B9','C9') if p!='V')
    audit_development()
    audit_C()
    print('PASS frozen inputs, versions and final receipts')
if __name__=='__main__':main()

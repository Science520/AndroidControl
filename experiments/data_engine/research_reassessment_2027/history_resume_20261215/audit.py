"""CPU reproduction. All output is aggregate except path/digest inventories."""
import argparse
from collections import Counter
import random
import numpy as np
from protocol import *

def index(records, ids):
    out = {}
    for row in records:
        i = row['source_id']
        assert i not in out, 'duplicate source'
        out[i] = row
    assert set(out)==set(ids) and len(ids)==len(out)
    return [out[i] for i in ids]

def data():
    inv = get(OLD/'history_inputs.json')
    known = get(OLD/'input_hashes.json')
    def checked(p):
        record(p,inv[str(p.relative_to(ROOT))])
        return list(rows(p))
    for k in ('cross_condition/interventions.py','cross_condition/cross_eval.py',
              'cross_condition/per_action_analysis.md','cross_condition/analyse_supplement.py',
              'cross_condition/REPORT.md','stage3/format_shift_results.md','lora/build_data.py',
              'reassessment_20261215/EVIDENCE.md','reassessment_20261215/marker.py',
              'reassessment_20261215/pilot.py'):
        record(RR/k)
    val=checked(A/'data/eval_validation.jsonl')
    ids=[r['source_id'] for r in val]
    assert len(set(ids))==len(ids)==690 and len(set(r['episode_id'] for r in val))==137
    seq={}
    for r in sorted(val,key=lambda r:r['step_id']):
        assert r['split']=='validation'
        prev=seq.setdefault(r['episode_id'],[])
        assert r['step_id']==len(prev) and r['history']==prev[-3:]
        prev.append(r['target'])
        record(ROOT/r['screenshot'],r['screenshot_sha256'])
    man=A/'data/manifest.json'
    train=A/'data/train_subset.jsonl'
    record(train,get(man)['files'][train.name]['sha256'])
    tr=list(rows(train))
    assert len(tr)==4000 and not {r['episode_id'] for r in tr}&set(seq)
    assert all(r['split']=='train' and (r['step_id']==0)==(not r['history']) for r in tr)
    h0=[r for r in tr if not r['history']]
    facts={'train_starts':len(h0),'train_open_start':sum(r['target']['action']=='open_app' for r in h0),
           'train_open_later':sum(r['target']['action']=='open_app' for r in tr if r['history'])}
    old=archived('train_masked.seed1_frozen.py')
    assert old.SYSTEM==T.SYSTEM and old.RADIUS==T.RADIUS and old.TYPES==T.TYPES
    assert all(old.user_text(r,'goal_history')==T.user_text(r,'goal_history') for r in tr+val)
    cells={k:[] for k in ['D','N','I2','G']}
    for seed in SEEDS:
        exp=[]
        rng=random.Random(seed)
        for _ in range(2):
            order=list(range(len(tr)))
            rng.shuffle(order)
            exp.extend((tr[j]['source_id'],tr[j]['screenshot_sha256']) for j in order)
        for cond in ['goal_history','goal']:
            run=A/'runs'/f'{cond}_seed{seed}'
            if cond=='goal' and not run.exists():
                assert seed==SEEDS[-1]
                continue
            conf=get(run/'config.json')
            res=get(run/'result.json')
            assert res['completed'] and res['optimizer_steps']==2000 and conf['seed']==seed and conf['condition']==cond
            assert conf['model_revision']==REV and conf['system_prompt_sha256']==sha(T.SYSTEM)
            assert conf['data_manifest_sha256']==record(man) and not conf['final_test_used']
            assert conf['source_code_sha256'] in (digest(A/'train_masked.py'),digest(A/'train_masked.seed1_frozen.py'))
            assert all(conf[k]==v for k,v in PIXELS.items())
            assert [(x['source_id'],x['screenshot_sha256']) for x in rows(run/'exposures.jsonl')]==exp
            if cond=='goal_history':
                baseline=conf
            else:
                assert all(conf[k]==baseline[k] for k in 'schedule_sha256 lora image_exposure_budget learning_rate batch_size gradient_accumulation steps optimizer weight_decay warmup_steps'.split())
            cp=run/'checkpoint-02000'
            m=get(cp/'manifest.json')
            assert m['step']==2000
            for name,h in m['files'].items():
                record(cp/name,h)
                if cond=='goal_history':
                    assert h==known[str((cp/name).relative_to(ROOT))]
            for arm in (['I2','D','N'] if cond=='goal_history' else ['G']):
                if arm in ('I2','G'):
                    p=run/'predictions_validation.jsonl'
                    pred=checked(p) if arm=='I2' else list(rows(p))
                else:
                    cell={'D':'I1','N':'I1_Bm'}[arm]
                    p=C/'predictions'/run.name/cell/'validation.jsonl'
                    pred=checked(p)
                    meta=get(p.with_suffix('.meta.json'))
                    assert meta['seed']==seed and meta['inference']==cell and not meta['image_swapped']
                    assert meta['decoding']==dict(DECODE,batch_size=1)
                    assert meta['adapter_sha256']==m['files']['adapter_model.safetensors']
                    for k,path in [('config',run/'config.json'),('predictions',p),('train_masked',A/'train_masked.py'),
                                   ('cross_eval',C/'cross_eval.py'),('interventions',C/'interventions.py')]:
                        assert meta[k+'_sha256']==record(path)
                ordered=index(pred,ids)
                for r,e in zip(val,ordered):
                    assert e['episode_id']==r['episode_id'] and e['truth_type']==r['target']['action']
                    ok,typ,_=classify(e['raw_output'],r['target'])
                    assert ok==e['step_correct'] and (typ!='invalid')==e['valid'] and typ==e.get('pred_type','invalid')
                    if arm in ('D','N'):
                        assert e['user_text']==prompt(r['goal'],arm)
                    else:
                        assert T.user_text(r,cond)==(prompt(r['goal'],'D') if arm=='G' else prompt(r['goal'],'I2',r['history']))
                cells[arm].append(ordered)
    for d,n,i in zip(cells['D'],cells['N'],cells['I2'],strict=True):
        for r,x,y,z in zip(val,d,n,i):
            assert x['image_grid_thw']==y['image_grid_thw']
            if r['step_id']==0:
                assert y['user_text']==T.user_text(r,'goal_history')
                assert y['raw_output']==z['raw_output'] and y['prompt_tokens']==z['prompt_tokens']
    facts.update(native_first_raw_equal=411,goal_seeds=SEEDS[:len(cells['G'])])
    return val,{k:[[e['raw_output'] for e in seed] for seed in x] for k,x in cells.items()},facts

class Paired:
    """Matrices are seed by state. Same whole-episode draws for every statistic."""
    def __init__(self,ep):
        self.ep,self.idx=np.unique(ep,return_inverse=True)
        n=len(self.ep)
        self.w=np.random.default_rng(20261215).multinomial(n,np.ones(n)/n,size=10000).astype(float)
        self.den={}
    def means(self,y,mask):
        ids=self.idx[mask]
        assert len(ids)
        v=y[:,mask]
        key=mask.tobytes()
        if key not in self.den:
            self.den[key]=self.w@np.bincount(ids,minlength=len(self.ep)).astype(float)
        num=self.w@np.bincount(ids,v.mean(0),minlength=len(self.ep))
        with np.errstate(invalid='ignore'):
            return v.mean(1),num/self.den[key]
    @staticmethod
    def summarize(stat):
        seeds,b=stat
        q=np.nanquantile(b,[.025,.975])
        return dict(pp=round(100*float(seeds.mean()),5),ci=np.round(q*100,5).tolist(),
                    per_seed=np.round(seeds*100,5).tolist(),defined_draws=int(np.isfinite(b).sum()))
    def estimate(self,y,mask):
        return dict(self.summarize(self.means(y,mask)),sum=int(y[:,mask].sum()),states=int(mask.sum()),
                    episodes=len(np.unique(self.idx[mask])),seed_steps=int(y[:,mask].size))

def plus(a,b,scale=1):
    return tuple(x+scale*y for x,y in zip(a,b))

def outcomes(val,x):
    z=[[classify(raw,r['target']) for raw,r in zip(seed,val,strict=True)] for seed in x]
    ok=np.array([[int(a) for a,b,c in t] for t in z])
    types=np.array([[b for a,b,c in t] for t in z])
    names=np.array([[c for a,b,c in t] for t in z])
    return ok, types, names

def metrics(ok,t):
    fail=1-ok
    return dict(accuracy=ok,launch=(t=='open_app').astype(int),invalid=(t=='invalid').astype(int),
                wait=(t=='wait').astype(int),wrong_wait=fail*(t=='wait'),
                other_errors=fail*~np.isin(t,['open_app','invalid','wait']),
                wrong_click=fail*(t=='click'))

def partition(p,mask,prev,curr):
    a,t,_=prev
    b,u,_=curr
    x=t=='open_app'
    y=u=='open_app'
    net=b-a
    comp={}
    for name,m in [('exit_launch',x&~y),('enter_launch',~x&y),('both_launch',x&y),('neither_launch',~x&~y)]:
        comp[name]=dict(count=int(m[:,mask].sum()),gains=int(((net==1)&m)[:,mask].sum()),
                        losses=int(((net==-1)&m)[:,mask].sum()),net=p.estimate(net*m,mask))
    comp['any_launch']=p.estimate(net*(x|y),mask)
    comp['total']=p.estimate(net,mask)
    assert comp['total']['sum']==comp['any_launch']['sum']+comp['neither_launch']['net']['sum']
    return comp

def analyze(val,raw):
    p=Paired([v['episode_id'] for v in val])
    out={k:outcomes(val,z) for k,z in raw.items()}
    m={k:metrics(*z[:2]) for k,z in out.items()}
    g=np.array([v['target']['action'] for v in val])
    first=np.array([v['step_id']==0 for v in val])
    launch=g=='open_app'
    later=~first
    assert first.sum()==137 and launch.sum()==45 and not (launch&later).any()
    masks=dict(all=first|later,start=first,start_launch=launch,start_other=first&~launch,later=later)
    diff=out['D'][0]-out['N'][0]
    stats={k:p.estimate(diff,v) for k,v in masks.items()}
    stats['all_except_gold_launch']=p.estimate(diff,~launch)
    stats['history_contrasts']={a+'-'+b:{k:p.estimate(out[a][0]-out[b][0],v) for k,v in masks.items()}
                                for a,b in [('I2','D'),('I2','N')]}
    stats['cells']={a:{k:{metric:p.estimate(x,v) for metric,x in ms.items()} for k,v in masks.items()} for a,ms in m.items()}
    for label,subset in [('interaction',first),('no_launch_interaction',first&~launch)]:
        stats[label]=p.summarize(plus(p.means(diff,later),p.means(diff,subset),-1))
    shared=sorted(set(g[first])&set(g[later]))
    act={}
    for t in sorted(set(g)):
        act[t]={k:p.estimate(diff,mask&(g==t)) for k,mask in [('start',first),('later',later)] if (mask&(g==t)).any()}
    stats['action_strata']=act
    stats['standardized']={}
    for weight,base in [('pooled',first|later),('early',first),('late',later),('equal',None)]:
        weights=np.array([int((base&(g==t)).sum()) if base is not None else 1 for t in shared],float)
        weights/=weights.sum()
        z={}
        for label,phase in [('start',first),('later',later)]:
            agg=(0,0)
            for w,t in zip(weights,shared):
                agg=plus(agg,p.means(diff,phase&(g==t)),w)
            z[label]=agg
        z['interaction']=plus(z['later'],z['start'],-1)
        stats['standardized'][weight]=dict(weights=dict(zip(shared,weights.tolist())),**{k:p.summarize(x) for k,x in z.items()})
    stats['later_partition_N_to_D']=partition(p,later,out['N'],out['D'])
    stats['later_partition_N_to_I2']=partition(p,later,out['N'],out['I2'])
    stats['later_launch_delta']=p.estimate(m['D']['launch']-m['N']['launch'],later)
    stats['later_launch_transitions_by_type']=dict(Counter(f'{t} -> {u}' for t,u in zip(out['N'][1][:,later].flat,out['D'][1][:,later].flat) if 'open_app' in (t,u)))
    init={v['episode_id']:v['target']['app_name'].strip().casefold() for v in val if v['target']['action']=='open_app'}
    names=np.array([init.get(v['episode_id'],'') for v in val])
    known=later&(names!='')
    stats['app_identity']={}
    for arm,(ok,typ,app) in out.items():
        proposed=typ=='open_app'
        stats['app_identity'][arm]=dict(known_states=int(known.sum()),known_proposals=int(proposed[:,known].sum()),
            same=int((proposed&(app==names))[:,known].sum()),unknown_proposals=int(proposed[:,later&~known].sum()))
    n=len(raw['G'])
    stats['matched_goal_only']={a+'-G':{k:p.estimate(out[a][0][:n]-out['G'][0],mask) for k,mask in masks.items()} for a in ['I2','D','N']}
    stats['matched_D_minus_G_launch_later']=p.estimate(m['D']['launch'][:n]-m['G']['launch'],later)
    return stats

def summary(s):
    for k in ['all','start','start_launch','start_other','later','interaction','no_launch_interaction','all_except_gold_launch','later_launch_delta','app_identity','later_partition_N_to_D','later_launch_transitions_by_type','action_strata']:
        print(k,s[k])
    print('standardization',s['standardized']['pooled'])
    for k,v in s['cells'].items():
        print(k,[(x,v[x]['accuracy']['pp'],v[x]['launch']['sum'],v[x]['invalid']['sum']) for x in v])
    print('matched',[(a,v['all'],v['later']) for a,v in s['matched_goal_only'].items()])

def selftest():
    assert index([{'source_id':'b'},{'source_id':'a'}],['a','b'])[0]['source_id']=='a'
    for x in [[],[{'source_id':'a'}]*2]:
        try: index(x,['a'])
        except AssertionError: continue
        raise AssertionError('bad ID set accepted')
    p=Paired([1,1,2,2])
    v=np.ones(4,bool)
    a=(np.array([[0,1,0,1]]),np.array([['open_app','click','wait','type']]),None)
    b=(np.array([[1,0,1,1]]),np.array([['click','open_app','click','type']]),None)
    d=partition(p,v,a,b)
    assert d['exit_launch']['gains']==d['enter_launch']['losses']==1 and d['total']['sum']==1
    assert p.estimate(a[0],v)['ci']==[50,50]
    assert classify('broken',{'action':'click'})[:2]==(False,'invalid')
    print('PASS ID alignment, missing/duplicate rejection, transitions, episode resampling and invalid retention')

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    g=ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--summary',action='store_true')
    g.add_argument('--self-test',action='store_true')
    g.add_argument('--repo',type=Path)
    args=ap.parse_args()
    if args.summary:
        if (HERE/'aggregate.json').exists(): summary(get(HERE/'aggregate.json'))
        else: print('Independent reproduction: I1 minus I1_Bm, 690 validation steps, whole episodes, 10000 draws.')
    elif args.self_test:
        selftest()
    else:
        assert args.repo.resolve()==ROOT
        val,raw,facts=data()
        s=analyze(val,raw)
        s['integrity']=facts
        save(HERE/'aggregate.json',s)
        save(HERE/'audit_inputs.json',INPUTS)
        summary(s)
        print(facts)


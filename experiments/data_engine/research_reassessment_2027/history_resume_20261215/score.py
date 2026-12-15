"""Score one complete experiment. Missing, mixed or duplicate rows fail. Invalid actions stay."""
import sys
import numpy as np
from protocol import *
from experiment import cases,arms,payload,OUT,PRIVATE,PHASES
from audit import Paired,outcomes,metrics,partition
from blind import pack

def align(lines,requests,seed):
    expected={x['id']:x for x in requests}
    assert len(expected)==len(requests)
    result={}
    for x in lines:
        i=x['id']
        assert i not in result and i in expected and x['seed']==seed
        assert x['sha']==expected[i]['sha'] and x['text_hash']==sha(expected[i]['text'])
        assert isinstance(x['raw'],str)
        result[i]=x['raw']
    assert result.keys()==expected.keys()
    return result

def obtain(phase,val):
    req=get(PRIVATE/f'{phase}.json')
    assert req==payload(phase,val)
    results=[align(rows(OUT/phase/f'{s}.jsonl'),req,s) for s in SEEDS]
    names=['D','N','U','U2','flag'] if phase=='confirm' else list(arms(phase,val[0]))
    return {a:[[by[key(0,r['policy'] if a=='flag' else a,r['source_id'])] for r in val] for by in results] for a in names}

def archived_later(val):
    inv=get(OLD/'history_inputs.json')
    sources={}
    for a,i in [('N','I1_Bm'),('D','I1'),('I2',None)]:
        sources[a]=[]
        for seed in SEEDS:
            tag=f'goal_history_seed{seed}'
            p=C/'predictions'/tag/i/'validation.jsonl' if i else A/'runs'/tag/'predictions_validation.jsonl'
            record(p,inv[str(p.relative_to(ROOT))])
            by={r['source_id']:r for r in rows(p)}
            assert len(by)==690
            sources[a].append([by[v['source_id']]['raw_output'] for v in val])
    return sources

def compare(val,raw,phase):
    p=Paired([v['episode_id'] for v in val])
    later=np.array([v['step_id']>0 for v in val])
    gold=np.array([v['target']['action']=='open_app' for v in val])
    if phase=='confirm':
        # Route from the recorded controller flag. Unknown events always use literal U.
        policy_names={'S2':'N','R2':'D','U':'U'}
        route=[[raw[policy_names[r['policy']]][s][i] for i,r in enumerate(val)] for s in range(len(SEEDS))]
        raw={**raw,'route':route}
    z={k:outcomes(val,x) for k,x in raw.items()}
    cells={}
    for a,(ok,t,_) in z.items():
        assert ok.shape==(3,len(val))
        m=metrics(ok,t)
        m['wrong_launch']=(1-ok)*(t=='open_app')
        m['suppressed_gold_launch']=(gold&(t!='open_app')).astype(int)
        assert np.all(m['wrong_launch']+m['wrong_wait']+m['invalid']+m['other_errors']+ok==1)
        cells[a]=m
    if phase=='confirm':
        pairs=[('flag','U2'),('flag','D'),('flag','U'),('flag','N'),('flag','route'),
               ('route','D'),('route','U'),('U2','D'),('U','N')]
        masks={'interrupted':later,'start':~later,'required_launch_start':~later&gold,
               'other_start':~later&~gold,'balanced':np.ones(len(val),bool)}
        primary='flag-U2'
    else:
        pairs=[('R','U'),('R','D'),('R','N'),('U','D'),('U','N'),('I2','R'),('I2','U')]
        if phase=='detail': pairs=[('F','R'),('F','I2')]
        if phase=='full': pairs=[('Full','R'),('Full','I2')]
        masks={'interrupted':later}
        primary='-'.join(pairs[0])
    result=dict(phase=phase,primary=primary,groups={})
    for label,mask in masks.items():
        if not mask.any():
            result['groups'][label]=None
            continue
        est=lambda x:p.estimate(x,mask)
        summary={a:{k:est(x) for k,x in data.items()} for a,data in cells.items()}
        contrasts={a+'-'+b:{k:est(cells[a][k]-cells[b][k]) for k in cells[a]} for a,b in pairs}
        result['groups'][label]=dict(cells=summary,contrasts=contrasts)
    a,b=pairs[0]
    result['primary_partition']=partition(p,later,z[b],z[a])
    if phase=='confirm' and (~later&gold).any():
        result['required_launch_transitions']={base:partition(p,~later&gold,z[base],z['flag'])
                                               for base in ('N','U','U2','D')}
    return result

def main(phase):
    val=cases(phase)
    raw=obtain(phase,val)
    if phase=='pilot':
        raw.update(archived_later(val))
    if phase in ('detail','full'):
        raw.update(obtain('pilot',val))
        raw.update(archived_later(val))
    s=compare(val,raw,phase)
    save(OUT/phase/'scores.json',s)
    if phase=='pilot':
        pack(val,raw,['R','U'],'pilot')
    print(s['primary'],s['groups']['interrupted']['contrasts'][s['primary']]['accuracy'])

if __name__=='__main__':
    assert len(sys.argv)==2 and sys.argv[1] in PHASES
    main(sys.argv[1])


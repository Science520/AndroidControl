"""Post-hoc aggregate accounting of the already frozen C outcomes. No effect decisions."""
from v2 import *
from deliver import table
def declared(raw):
    def strict(items):
        if len(dict(items))!=len(items):raise ValueError
        return dict(items)
    try:v=json.loads(raw,object_pairs_hook=strict)
    except ValueError:return None
    if type(v)==dict and isinstance(v.get('action'),str):return v['action']
def run():
    assert read(P/'status.json')['state']=='DONE' and (F/'C3_results.json').exists()
    d=proof('C3')
    data=read(d/'metrics.json')
    m={(x['s'],x['i'],x['a']):x for x in data}
    cases=read(P/'C.cases')
    truth=read(P/'C.gold')
    agg=[];rescues=[]
    for label in ['T','T_event','T_kind']:
        detail=collections.Counter(same_as_latest=0,earlier_only=0,not_in_history=0)
        paired=collections.Counter()
        for s in SEEDS:
            out={x['id']:x['raw'] for x in rows(d/f'{s}.jsonl')}
            for i,v in enumerate(cases):
                sid=v['source_id']
                def pred(a):return declared(out[key(0,a,sid)])
                x=m[s,i,label];b=m[s,i,'T']
                f=pred(label)
                detail['history_arg_free']+=int(all(a['action'] in ('home','back','wait') for a in v['history']))
                detail['reference_matches_latest']+=int(truth[sid]['action']==v['history'][-1]['action'])
                detail['declared_matches_latest']+=int(f==v['history'][-1]['action'])
                if x['omission']:
                    h=[a['action'] for a in v['history']]
                    detail['omission']+=1
                    detail['same_as_latest' if f==h[-1] else 'earlier_only' if f in h else 'not_in_history']+=1
                    detail['omitted_but_declared_correct']+=int(f==truth[sid]['action'])
                if x['no_arg_valid']:
                    detail['legitimate_no_arg']+=1
                    detail['correct_no_arg']+=int(x['Y'])
                if label!='T':
                    t=pred('T')
                    same=t==f and f is not None
                    if b['Y']!=x['Y']:
                        paired[('gain_' if x['Y'] else 'loss_')+('same_type' if same else 'changed_or_missing_type')]+=1
                    if b['I'] and x['Y']:
                        paired['invalid_to_correct']+=1
                        paired['invalid_to_correct_same_type']+=int(same)
                    if b['omission'] and x['Y']:paired['omission_to_correct']+=1
        assert sum(detail[a] for a in ('same_as_latest','earlier_only','not_in_history'))==detail['omission']
        agg.append(dict(arm=label,**detail))
        if label!='T':
            expected=read(F/'C3_results.json')['C3']['all'][f'Y_{label}-T']
            assert expected['wins']==paired['gain_same_type']+paired['gain_changed_or_missing_type']
            assert expected['losses']==paired['loss_same_type']+paired['loss_changed_or_missing_type']
            rescues.append(dict(arm=label,**paired))
    table('posthoc_omissions.csv',agg);table('posthoc_gains.csv',rescues)
    print('PASS post hoc aggregate omission and transition counts')
if __name__=='__main__':run()

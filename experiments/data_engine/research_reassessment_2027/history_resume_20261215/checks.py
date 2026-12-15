"""Additional aggregate checks, including a deployment-feasible retrospective routing control."""
from audit import *
def main():
    inv=get(HERE/'audit_inputs.json')
    def read(p):
        record(p,inv[str(p.relative_to(ROOT))])
        return list(rows(p))
    val=read(A/'data/eval_validation.jsonl')
    ids=[v['source_id'] for v in val]
    pred={}
    for a,i in [('N','I1_Bm'),('D','I1'),('I2',None)]:
        raw=[]
        for seed in SEEDS:
            name=f'goal_history_seed{seed}'
            f=C/'predictions'/name/i/'validation.jsonl' if i else A/'runs'/name/'predictions_validation.jsonl'
            raw.append([x['raw_output'] for x in index(read(f),ids)])
        pred[a]=outcomes(val,raw)
    start=np.array([v['step_id']==0 for v in val])
    g=np.array([v['target']['action'] for v in val])
    allrows=np.ones(len(g),bool)
    p=Paired([v['episode_id'] for v in val])
    d,t,ad=pred['D']
    n,u,an=pred['N']
    b=pred['I2'][0]
    c=np.where(start,n,d)
    init={v['episode_id']:v['target']['app_name'].strip().casefold() for v in val if v['target']['action']=='open_app'}
    names=np.array([init.get(v['episode_id'],'') for v in val])
    known=(names!='')&~start
    exit=(u=='open_app')&(t!='open_app')
    same=exit&(an==names)
    s={'route_if_start_N_else_D':{k:p.estimate(y,allrows) for k,y in [('agreement',c),('minus_D',c-d),('minus_N',c-n),('I2_minus_rule',b-c)]},
       'exit_with_known_initial':int(exit[:,known].sum()),'same_as_initial_on_exit':int(same[:,known].sum()),
       'app_name_change_on_both':int(((u=='open_app')&(t=='open_app')&(ad!=an))[:,~start].sum()),
       'history_gap_by_type':{str(k):{a:p.estimate(b-pred[a][0],g==k)['pp'] for a in ['N','D']} for k in sorted(set(g))},
       'lost_launch_to_wrong_app':int(((n==1)&(d==0)&(t=='open_app'))[:,g=='open_app'].sum()),
       'lost_launch_to_nonlaunch':int(((n==1)&(d==0)&(t!='open_app'))[:,g=='open_app'].sum()),
       'recovered_gold_launch':int(((n==0)&(d==1))[:,g=='open_app'].sum()),
       'unknown_initial_change':p.estimate(d-n,(names=='')&~start)}
    original=list(s)
    # This is a signed accounting share, not a mediated percentage.
    num=p.means((d-n)*((t=='open_app')|(u=='open_app')),~start)
    den=p.means(d-n,~start)
    w=den[1]!=0
    s['net_share']=dict(percent=100*float(num[0].mean()/den[0].mean()),
        seed_percent=(100*num[0]/den[0]).tolist(),defined=int(w.sum()),
        ci=np.quantile(100*num[1][w]/den[1][w],[.025,.975]).tolist())
    s['other_switches']={}
    for name,mask in [('type_changed',t!=u),('same_type',t==u),('both_click',(t=='click')&(u=='click'))]:
        sub=(u!='open_app')&(t!='open_app')&mask
        s['other_switches'][name]=p.estimate((d-n)*sub,~start)
    s['wrong_click_change']=p.estimate((1-d)*(t=='click')-(1-n)*(u=='click'),~start)
    s['launch_exits_by_episode']=len(set(r['episode_id'] for j,r in enumerate(val) if not start[j] and exit[:,j].any()))
    s['launch_starts_by_episode']=len(set(r['episode_id'] for j,r in enumerate(val) if not start[j] and (u[:,j]=='open_app').any()))
    s['deletion_reduction_fraction_of_native_gap']=float((d-n)[:,~start].sum()/(b-n)[:,~start].sum())
    # Reproduce original within-subset draw stream as a sensitivity.
    q=Paired([v['episode_id'] for v in val if v['step_id']])
    s['later_only_draw_stream']=q.estimate((d-n)[:,~start],np.ones(553,bool))
    a=get(HERE/'judgments.json')
    m=get(HERE/'private/archive_mapping.json')
    assert set(a)==set(m)
    s['review']=dict(Counter(m[k]['group']+' / '+a[k][0] for k in m))
    s['review_hashes']={name:digest(HERE/name) for name in ['private/archive_blind.json','private/archive_mapping.json','judgments.json']}
    print(s)
    original+=['later_only_draw_stream','review','review_hashes']
    save(HERE/'checks.json',{k:s[k] for k in original})
    save(HERE/'decomposition.json',{k:v for k,v in s.items() if k not in original})
if __name__=='__main__': main()

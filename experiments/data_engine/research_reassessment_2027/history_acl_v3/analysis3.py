"""Complete paired comparisons, transition accounting and heterogeneity. CPU only."""
from inference import *
import re,itertools
fields='Y A V AV VY I W free missing far pointer_err alias'.split()
def task(x):
    for cat,words in [('communication','message email send share reply call'),('settings','settings enable disable turn change'),('lookup','find search look check show view'),('creation','add create make write set')]:
        if set(re.findall(r'\b\w+\b',x.casefold()))&set(words.split()):return cat
    return 'other'
def inputs_for(c):
    f=V2/'private' if c=='C' else J if c=='A' else P
    a=cohort(c)
    cases=read(f/f'{a}.cases');gold=read(f/f'{a}.gold')
    y=[gold[x['source_id']] for x in cases]
    assert len(gold)==len(cases)==len(set(x['source_id'] for x in cases))
    return cases,y
def stats(c):
    cases,gold=inputs_for(c);n=len(cases)
    ss=policies(c);arms=ARMS if c=='A' else C_ARMS
    check=read(P/f'{c}.checked')
    assert digest(P/f'{c}.metrics')==check['metrics']
    m=read(P/f'{c}.metrics');z={(r['a'],r['i'],r['s']):r for r in m}
    assert len(z)==len(m)==n*len(ss)*len(arms)==check['n']
    arr={a:{k:np.array([[z[a,i,s][k] for s in ss] for i in range(n)]) for k in fields+['decl']} for a in arms}
    main={};cells=[];dif=[];tr=[]
    for a in arms:
        for k in fields:main[k+'_'+a]=100*arr[a][k]
        for j,s in enumerate(['all',*ss]):
            v={k:int((arr[a][k] if not j else arr[a][k][:,j-1]).sum()) for k in fields}
            assert v['Y']==v['A']-v['AV']-v['VY'] and v['Y']+v['W']+v['I']==n*(1 if j else len(ss))
            cells.append(dict(cohort=c,arm=a,policy=s,n=n*(1 if j else len(ss)),**v))
    pairs=[(a,'D') for a in arms if a!='D']+[('H','T')]
    if c!='A':pairs+=[(a+'_'+b,a) for a in 'TH' for b in ('event','kind')]
    for a,b in pairs:
        ab=a+'-'+b
        for k in fields:main[k+'_'+ab]=100*(arr[a][k]-arr[b][k])
        for j,s in enumerate(['all',*ss]):
            def val(a,k):return arr[a][k] if not j else arr[a][k][:,j-1]
            for src,dst in itertools.product('IWY',repeat=2):
                tr.append(dict(cohort=c,policy=s,before=b,after=a,source=src,dest=dst,n=int((val(b,src)*val(a,dst)).sum())))
            row={k:int((val(a,k)-val(b,k)).sum()) for k in fields}
            same=(val(a,'decl')==val(b,'decl'))&(val(a,'decl')!=None)
            dy=val(a,'Y')-val(b,'Y')
            dif.append(dict(cohort=c,policy=s,comparison=ab,n=dy.size,wins=int((dy==1).sum()),losses=int((dy==-1).sum()),same_win=int((same&(dy==1)).sum()),same_loss=int((same&(dy==-1)).sum()),**row))
    if c!='A':
        for b in ('event','kind'):
            main['interaction_'+b]=main['I_H_'+b+'-H']-main['I_T_'+b+'-T']
    result=report(c,main)
    essential=['Y_T-D','Y_H-D','Y_H-T','I_T','missing_T']+([] if c=='A' else ['Y_T_kind-D','Y_T_kind-T','Y_T_event-T','Y_T_event-D','interaction_event','interaction_kind','I_T_kind','I_T_event'])
    strata=collections.defaultdict(list)
    for i,(x,v) in enumerate(zip(cases,gold,strict=True)):
        a=v['action'];h=[u['action'] for u in x['history']]
        labels=['length_'+str(len(h)),'ref_'+a,'task_'+task(x['goal']),'no_args' if a in ('back','home','wait') else 'needs_args','latest' if h[-1]==a else 'earlier' if a in h else 'absent','any_repeat' if a in h else 'not_latest','exact_last' if x['history'][-1]==v else 'not_exact_last']
        for label in set(labels):strata[label].append(i)
    strata['not_latest']=[i for i,(x,v) in enumerate(zip(cases,gold)) if x['history'][-1]['action']!=v['action']]
    for a in 'click long_press type open_app scroll wait back home'.split():strata['ref_'+a]
    for a in 'communication settings lookup creation other'.split():strata['task_'+a]
    for a in 'latest earlier absent any_repeat not_latest no_args needs_args exact_last not_exact_last length_1 length_2 length_3'.split():strata[a]
    for label,idx in sorted(strata.items()):
        result+=report(c,{k:main[k][idx] for k in essential},label)
    for j,s in enumerate(ss):result+=report(c,{k:v[:,j:j+1] for k,v in main.items() if k in essential},'seed_'+str(s))
    table(c+'_effects.csv',result);table(c+'_arms.csv',cells);table(c+'_paired.csv',dif);table(c+'_transitions.csv',tr)
    log(c,n,len(result),'done')
    return main,{r['metric']:r for r in result if r['group']=='all'}
def decision(v):
    a,b=v['Y_T-D'],v['Y_T_kind-D']
    return dict(joint=bool(a['adjhi']<0<b['adjlo']),direct=v['Y_T_kind-T']['lo']>0,individual=sum(x<0<y for x,y in zip(json.loads(a['seeds']),json.loads(b['seeds']))),T=a,kind=b,difference=v['Y_T_kind-T'],event=v['interaction_event'])
if __name__=='__main__':
    if sys.argv[1]=='archive':
        stats('A');m,v=stats('C')
        assert math.isclose(v['interaction_event']['est'],209/30)
        assert decision(v)['individual']==2
    elif sys.argv[1]=='all':
        e,v=stats('E');o,u=stats('O');g,w=stats('G')
        assert policies('E')[:2]==policies('G')
        table('matched.csv',report('E-G',{k:e[k][:,:2]-g[k] for k in ['Y_T_kind-T','Y_T-D','Y_T_kind-D','Y_H-D','I_T','interaction_event','interaction_kind']}))
        put(F/'verdict.json',dict(E=decision(v),O=decision(u),G=decision(w)),True)
    else:raise ValueError

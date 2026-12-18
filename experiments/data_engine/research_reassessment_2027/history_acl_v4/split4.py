from archive4 import *
import re,itertools,math
def split():
    x=read(Q/'N.cases')
    ds={u['source_id']:u for u in rows(RR.parent/'second_dataset/gui_odyssey/common/records_eligible.jsonl')}
    assert len(x)==len(set(ds[y['source_id']]['episode_id'] for y in x))==562
    assert not {a['source_id'] for a in read(V/'private/O.cases')}&{a['source_id'] for a in x}
    old=list(rows(RR.parent/'second_dataset/gui_odyssey/train/data/train_subset.jsonl'))
    summary={}
    for cohort,raw in [('N',x),('E',read(V/'private/E.cases'))]:
        if cohort=='E':
            ids={t["source_id"] for t in raw};lookup={r['source_id']:r['app_id'] for r in rows(RR.parent/'v2/A/records.jsonl') if r['source_id'] in ids}
            put(Q/'E.cases',raw,True)
        groups=[];nt=lambda s:re.sub(r'\d+','#',' '.join(s.lower().split()))
        for r in raw:
            if cohort=='N':
                k=ds[r['source_id']]
                assert k['goal']==r['goal']
                groups.append([dump(sorted(k['apps'])),k['meta_task'],nt(r['goal'])])
            else:groups.append([lookup[r['source_id']] or 'unknown',nt(r['goal']),nt(r['goal'])])
        put(Q/f'{cohort}.groups',groups,True)
        g=[nt(r['goal']) for r in raw]
        summary[cohort]=dict(n=len(raw),groups=[len(set(a)) for a in zip(*groups)],unknown=sum(a[0]=='unknown' for a in groups),lengths=collections.Counter(len(r['history']) for r in raw),overlap_goal_train=sum(u in {nt(t['goal']) for t in trainset_cached} for u in g),overlap_goal_prior_go=sum(u in {nt(t['goal']) for t in old} for u in g))
        print(cohort,summary[cohort])
    put(W/'split.json',summary,True)
def power():
    data=read(V/'private/C.metrics')
    m={(x['s'],x['i'],x['a']):x['missing'] for x in data}
    x=np.array([[m[s,i,'T']-m[s,i,'T_kind']-m[s,i,'H']+m[s,i,'H_kind'] for s in SEEDS] for i in range(1000)])
    rng=np.random.default_rng(910);results=[]
    for n in (300,490,562):
        for loss,de,sd in [(0,1,0),(.05,1.5,2),(.1,2,4)]:
            nn=int(n*(1-loss)/de)
            # Two independent centred paired proxy vectors per regime and two contracts averaged.
            v=x.mean(1)*100;v-=v.mean()
            e=np.concatenate([sum(sign*rng.choice(v,(250,nn)).mean(1)/2 for sign in (1,-1,1,-1)) for _ in range(80)])
            lo,hi=np.quantile(e,[.025,.975]);noise=rng.normal(0,sd/np.sqrt(3),len(e))
            for pp in [1,2,3,5]:
                results.append(dict(n=n,loss=loss,design=de,between_fit_sd=sd,change=pp,width=hi-lo,power=((e+pp<lo)|(e+pp>hi)).mean(),cross_fit_scenario=(np.abs(e+pp+noise)>1.96*math.hypot(e.std(),sd/np.sqrt(3))).mean(),proxy_sd=v.std()))
    savecsv('precision.csv',results)
if __name__=='__main__':
    trainset_cached=trainset()
    power();split()

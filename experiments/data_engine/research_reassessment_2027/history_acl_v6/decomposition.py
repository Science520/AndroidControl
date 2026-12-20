"""Partition the raw T rate difference, rekeying both counterfactual outputs to the requested field."""
from audit import *
from scipy.stats import t
def matched(f):
    gold=read(B/'N.gold');groups=co.defaultdict(list)
    for i,x in enumerate(xs):groups[L[i],gold[x['source_id']]['action']].append(i)
    counts=co.defaultdict(co.Counter)
    for seed,arm,path,h in read(Q/(f+'.scores')):
        p=Q/path;total=counts[seed]
        data=read(p)
        for r,line in zip(data,(p.parent/'outputs').open(),strict=True):
            if r['cell'][0]!='T':continue
            i=r['i'];z,h,o=r['cell'];match=int(h==o)
            total['pairs']+=match
            if not r['M']:continue
            k={'a':'action','k':'kind'}[o]
            raw=json.loads(line)[2]
            def copy(j):return any(raw==json.dumps({k:a['action']},separators=(',',':')) for a in xs[j]['history'])
            kind='rekey' if copy(i) else 'other'
            total[kind+str(match)]+=1
            g=groups[L[i],gold[xs[i]['source_id']]['action']]
            if len(g)>1:
                total['excess'+str(match)]+=copy(i)-sum(copy(j) for j in g if j!=i)/(len(g)-1)
            else:total['singleton']+=1
    rows=[]
    for kind in ['rekey','other','excess']:
        v=np.array([100*(c[kind+'1']-c[kind+'0'])/c['pairs'] for c in counts.values()])
        lo,hi=t.interval(.95,len(v)-1,loc=v.mean(),scale=v.std(ddof=1)/np.sqrt(len(v)))
        rows.append(dict(family=f,kind=kind,pairs=sum(c['pairs'] for c in counts.values()),matched=sum(c[kind+'1'] for c in counts.values()),mismatched=sum(c[kind+'0'] for c in counts.values()),delta=v.mean(),lo=lo,hi=hi))
    print(f,sum(c['singleton'] for c in counts.values()),sum(len(g)==1 for g in groups.values()))
    return rows
if __name__=='__main__':write('rekey',matched('s')+matched('q'))

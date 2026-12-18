from inputs4 import *
def donors(x,tok):
    groups=read(Q/'N.groups')
    by=collections.defaultdict(lambda:collections.defaultdict(set))
    lengths=[]
    for i,r in enumerate(x):
        types=tuple(a['action'] for a in r['history'])
        by[tuple(sorted(types))][types].add(i)
        lengths.append(len(tok.encode(T.dumps(r['history']))))
    match={};diff=[];same=0;context=0
    for stratum,seqs in sorted(by.items()):
        while len(seqs)>1:
            a,b=sorted(seqs,key=lambda t:(-len(seqs[t]),t))[:2]
            def metric(pair):
                i,j=pair
                return (groups[i][0]!=groups[j][0],groups[i][1]!=groups[j][1],abs(lengths[i]-lengths[j]),i,j)
            i,j=min(((i,j) for i in seqs[a] for j in seqs[b]),key=metric)
            same+=groups[i][0]==groups[j][0];context+=groups[i][1]==groups[j][1]
            diff.append(abs(lengths[i]-lengths[j]))
            seqs[a].remove(i);seqs[b].remove(j)
            for k in (a,b):
                if not seqs[k]:del seqs[k]
            match[i]=j;match[j]=i
    assert len(match)==318 and all(match[j]==i and i!=j for i,j in match.items())
    put(Q/'pairs',match,True)
    put(W/'donor.json',dict(eligible=len(x),assigned=len(match),blocks=len(diff),no_op=0,same_apps=same,same_template=context,mean_log_token_gap=sum(diff)/len(diff),max_gap=max(diff)),True)
    return match
def controls(x,tok,match):
    cells=[]
    for i in range(len(x)):
        group=[(z+'aa'+t,None) for z in 'HT' for t in 'rn']
        if i in match:group.extend([(z+'aab',match[i]) for z in 'HT'])
        cells.append((i,group))
    out=build('control','N',x,cells,tok)
    n=collections.Counter()
    for r in out:
        i=r['i'];z=r['cell'][0]
        if r['donor'] is None:
            base=len(tok.encode(render(x[i],z+'aab')))
            n[(r['cell'][-1],len(tok.encode(render(x[i],r['cell'])))-base)]+=1
    print('separator lengths',n)
if __name__=='__main__':
    from bind import proc_load
    tok=proc_load(False).tokenizer
    for f in 'NE':
        xs=read(Q/f'{f}.cases')
        for t in ('bp' if f=='N' else 'b'):
            out=build(f+t,f,xs,[(i,[(c,None) for c in matrix(t)]) for i in range(len(xs))],tok)
            for i,x in enumerate(xs):
                b=out[i*10:i*10+10]
                assert len({sha(dump(y)) for y in b})==10
                for y in b:
                    for u in b:
                        if u['cell'][0]!=y['cell'][0]:continue
                        a=u['cell'];d=y['cell']
                        assert len(u['ids'])==len(y['ids'])
                        assert sum(m!=n for m,n in zip(u['ids'],y['ids']))==(a[1]!=d[1])*len(x['history'])+(a[2]!=d[2])
        if f=='N':controls(xs,tok,donors(xs,tok))

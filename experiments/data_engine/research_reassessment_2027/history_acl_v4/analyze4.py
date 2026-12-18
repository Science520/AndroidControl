"""Apply to complete, unlocked families only. Fixed order is preserved by numeric input indices."""
from common4 import *
from estimates import *
from itertools import combinations
def by_id(src):
    return {(r['i'],r['cell']+('*' if r['donor'] is not None else '')):r for r in src}
def report(code,mm):
    rates=[];flows=[];changes=[];errors=[]
    for c,ms in mm.items():
        cells=sorted({k for i,k in ms[0]})
        assert len(ms)==3 and all(m.keys()==ms[0].keys() for m in ms)
        ids={k:sorted(i for i,a in ms[0] if a==k) for k in cells}
        for s,m in enumerate(ms):
            for k in cells:
                a=[m[i,k] for i in ids[k]]
                for err,n in collections.Counter(r['err'] for r in a).items():errors.append(dict(c=c,s=s,cell=k,error=err,count=n))
                for r in a:assert r['Y']+r['W']+r['I']==1 and r['Y']==r['A']-r['AV']-r['VY']
        for k in cells:
            for j,pol in enumerate([ms]+[[m] for m in ms]):
                a=[m[i,k] for i in ids[k] for m in pol]
                b={f:sum(x[f] for x in a) for f in 'M Y W I A V AV VY wrong free Y10 Y20'.split()}
                valid=len(a)-b['I']
                rates.append(dict(c=c,s=j-1,cell=k,n=len(a),**b,valid=valid,coverage=valid/len(a),conditional=b['Y']/valid if valid else ''))
        for h,k in combinations(cells,2):
            indices=sorted(set(ids[h])&set(ids[k]))
            a=[(m[i,h],m[i,k]) for m in ms for i in indices]
            counts={(v,w):sum(x[v]*y[w] for x,y in a) for v in 'IWY' for w in 'IWY'}
            assert sum(counts.values())==len(a)
            for (v,w),count in counts.items():
                flows.append(dict(c=c,before=h,after=k,src=v,dest=w,n=len(a),count=count,per100=100*count/len(a)))
            delta={f:sum(y[f]-x[f] for x,y in a) for f in ['Y','W','I','A','AV','VY','M']}
            assert sum(delta[v] for v in 'YWI')==0
            for v in 'YWI':assert delta[v]==sum(counts[w,v]-counts[v,w] for w in 'YWI')
            changes.append(dict(c=c,before=h,after=k,n=len(a),**delta))
    for f,data in [('rates',rates),('changes',changes),('flows',flows),('errors',errors)]:write(W/f'{code}_{f}.csv',data)
def main(code,mm):
    report(code,mm)
    groups=read(Q/(code[0]+'.groups'))
    n=len(groups)
    out=[];strata=[];summary=[]
    def allmetrics(f):
        return np.array([[[[mm[c][s][i,k+code[1]] [f] for k in CELLS] for c in (25,50,75)] for s in range(3)] for i in range(n)])
    mask=np.array([mm[25][0][i,'D-a'+code[1]]['ref'] not in ('home','back','wait') for i in range(n)])
    for f in ('M','I','Y','W','wrong','free','Y10','Y20','A'):
        x=allmetrics(f);vals=contrasts(x)
        out.extend(dict(endpoint=f,**a) for a in intervals(vals))
        if f not in ('M','Y'):continue
        keep={k:v for k,v in vals.items() if k in ['theta','50.K','50.detail.avg']}
        if mask.any():out.extend(dict(endpoint=f+'-refarg',**a) for a in intervals({k:v[mask] for k,v in keep.items()}))
        for label,g in zip(['apps','template','goal'],zip(*groups)):
            if len(set(g))<2:continue
            strata.extend(dict(endpoint=f,group=label,**a) for a in intervals(keep,g))
            for ix,u in enumerate(sorted(set(g))):
                ids=np.array(g)==u
                summary.append(dict(endpoint=f,group=label,index=ix,n=ids.sum(),theta=100*vals['theta'][ids].mean(),K=100*vals['50.K'][ids].mean()))
    for name,data in [('effects',out),('clusters',strata),('strata',summary)]:write(W/f'{code}_{name}.csv',data)
def controls(code,mm):
    report(code,mm)
    c,=mm
    ms=mm[c]
    pairs={int(k):v for k,v in read(Q/'pairs').items()}
    n=562
    out=[];curves=[]
    for t in 'bp':
        d={};utility={}
        def field(k,f):return np.array([[m[i,k+t][f] for m in ms] for i in range(n)])
        for f in ('Y','I','W','M','A','AV','VY','Y10','Y20'):
            for z in 'HT':
                a=field(z+'aa',f);b=field(z+'ka',f);base=field('D-a',f)
                d[f+'.'+z+'.rename']=b-a
                d[f+'.'+z+'.a-D']=a-base
                d[f+'.'+z+'.k-D']=b-base
                if t=='b':
                    role=np.array([[m[i,z+'aar'][f] for m in ms] for i in range(n)])
                    neutral=np.array([[m[i,z+'aan'][f] for m in ms] for i in range(n)])
                    d[f+'.'+z+'.role']=role-a
                    d[f+'.'+z+'.neutral']=neutral-a
                    d[f+'.'+z+'.role-neutral']=role-neutral
            d[f+'.detail.a']=field('Haa',f)-field('Taa',f)
            d[f+'.detail.k']=field('Hka',f)-field('Tka',f)
            d[f+'.interaction']=d[f+'.detail.a']-d[f+'.detail.k']
        for z in 'HT':
            for a in np.arange(41)/20:
                utility[f'{z}.{a:.2f}']=d['Y.'+z+'.rename']-a*d['W.'+z+'.rename']
        curves.extend(dict(instruction=t,**a) for a in intervals(utility))
        out.extend(dict(instruction=t,**a) for a in intervals(d))
    write(W/f'{code}_utility.csv',curves)
    write(W/f'{code}_effects.csv',out)
    donors={}
    for f in ('Y','I','W','M','A'):
        for z in 'HT':
            a,b,zero=[np.array([[m[i,k][f] for m in ms] for i in pairs]) for k in [z+'aab',z+'aab*','D-ab']]
            donors[f+'.'+z+'.true-D']=a-zero
            donors[f+'.'+z+'.donor-D']=b-zero
            donors[f+'.'+z+'.true-donor']=a-b
    write(W/f'{code}_donor.csv',intervals(donors,[min(i,j) for i,j in pairs.items()]))
def run():
    manifest=read(Q/'complete.json')
    assert all(digest(Q/k)==v for k,v in manifest['metrics'].items())
    for code,arms in manifest['sets'].items():
        log(code,'aggregate')
        mm={int(c):[by_id(read(Q/f)) for f in fs] for c,fs in arms.items()}
        if code in ('Nb','Np','Eb'):main(code,mm)
        else:controls(code,mm)
if __name__=='__main__':run()

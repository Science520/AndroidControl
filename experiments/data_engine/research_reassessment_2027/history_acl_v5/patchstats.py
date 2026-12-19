from stats5 import *
import random
def getrows(d):
    t=read(d.parent/'launch.json')['tasks'][d.name]
    with (d/'probe').open() as f:
        for line,r in zip(f,read(Q/t['inference']),strict=True):
            h,meta,outputs=json.loads(line)
            assert r['meta']==meta and sha(dump(r))==h
            yield meta,outputs
def l(a):return a[0]-a[1]
def locate(d):
    xs=list(getrows(d));assert len(xs)==40
    noise=max(abs(l(r[k])-l(r['base'])) for _,r in xs for k in ('single','right','repeat'))
    out=[]
    for k in xs[0][1]:
        if '_' not in k:continue
        layer,site=k.split('_')
        down=np.array([l(r['base'])-l(r[k]) for _,r in xs[::2]])
        up=np.array([l(r[k])-l(r['base']) for _,r in xs[1::2]])
        out.append(dict(layer=int(layer),site=site,rescue=down.mean(),damage=up.mean(),shift=(up+down).mean()/2,outside=np.mean([r[k][2] for _,r in xs])))
    save('localize',out)
    sel=max([r for r in out if r['site']!='branch'],key=lambda t:t['shift'])
    rand=random.Random(5111).choice([j for j in range(36) if j!=sel['layer']])
    put(W/'site.json',dict(layer=sel['layer'],site=sel['site'],random=rand,noise=noise,threshold=max(.5,2*noise),dev=digest(d/'probe'),base_outside=float(np.mean([r['base'][2] for _,r in xs]))),True)
def summarize(dirs):
    out=[];localrows=[]
    loc=read(W/'site.json')
    cutoff=loc['threshold']
    for d in dirs:
        t=read(d.parent/'launch.json')['tasks'][d.name]
        seed=t['seed']
        if Path(t['inference']).name=='patchN':
            groups=collections.defaultdict(list)
            for (w,z,u,i,h),r in getrows(d):groups[w,z,u].append(r)
            for (w,z,u),rs in groups.items():
                assert len(rs)==48
                for k in ('base','cross','self','wrong','random','zero','other'):
                    down=np.array([l(r['base'])-l(r[k]) for r in rs[::2]])
                    up=np.array([l(r[k])-l(r['base']) for r in rs[1::2]])
                    raw=np.array([l(x['base'])-l(y['base']) for x,y in zip(rs[::2],rs[1::2])])
                    out.append(dict(seed=seed,word=w,form=z,action=u,control=k,n=len(raw),matched_gap=raw.mean(),rescue=down.mean(),damage=up.mean(),mean_abs=(abs(down)+abs(up)).mean()/2,both_gt_noise=sum((down>cutoff)&(up>cutoff)),outside=np.mean([r[k][2] for r in rs])))
        else:
            groups=collections.defaultdict(dict)
            for (g,z,a,ctx,o,h),r in getrows(d):
                groups[z,a][g,ctx,o,h]=r['base']
            for (z,a),data in groups.items():
                contexts=['00','01','10','11'] if a!='ref' else ['00','11']
                for exp in ['name0','name1','order_a','order_k']:
                    js=collections.defaultdict(list)
                    lower=0;nc=0
                    for g in range(32):
                        gaps={}
                        for ctx in contexts:
                            u,v=([data[g,ctx,int(exp[-1]),h] for h in 'ak'] if exp.startswith('name') else [data[g,ctx,o,exp[-1]] for o in [0,1]])
                            gaps[ctx]=l(u)-l(v)
                        lower+=min(sum(sign*g>cutoff for g in gaps.values()) for sign in (1,-1))
                        nc+=len(contexts)
                        for x,y in itertools.combinations(contexts,2):
                            group='goal' if x[0]==y[0] else 'screen' if x[1]==y[1] else 'joint'
                            b,c=gaps[x],gaps[y]
                            js[group].append((abs(b-c),b*c<0 and min(abs(b),abs(c))>cutoff))
                    for group,obs in js.items():
                        localrows.append(dict(seed=seed,form=z,act=a,contrast=exp,changed=group,comparisons=len(obs),mean_abs_J=np.mean([x[0] for x in obs]),strong=sum(x[1] for x in obs),contexts=nc,bound_shared=lower,outside=np.mean([x[2] for x in data.values()]),quote=np.mean([x[5] for x in data.values()])))
    save('reversals',localrows);save('interventions',out)

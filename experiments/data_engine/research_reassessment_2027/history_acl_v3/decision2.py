from protocol3 import *
from statistics import NormalDist
import csv
def focus(path,keys,n,level):
    out=[]
    for z in csv.DictReader(path.open()):
        if z['group']!='all' or z['metric'] not in keys:continue
        se=float(z['sd'])/math.sqrt(n)
        out.append(dict(metric=z['metric'],n=n,source=path.name,sd=float(z['sd']),se=se,half_width=se*NormalDist().inv_cdf((1+level)/2),interval=level))
    return out
if __name__=='__main__':
    assert proof('P2') and read(P/'status.json')['cleanup_verified']
    t=now()
    text="""Adversarial P2 on the same C sample. Spacing decreases S(T) by 0.911 [0.754, 1.070] but increases S(H) by 1.011 [0.856, 1.174]. S(T) remains positive at 1.315. Exact adjacency is unnecessary for that narrow odds contrast. The T minus H interaction shrinks to 0.031 [−0.173, 0.238]. The absent shift difference 0.292 [0.122, 0.465] fails the null expectation. Mean mass outside the two candidates rises to 44.00%, exceeding the 25% interpretability warning. The numerical tests still pass. Do not identify the other tokens or call this loss of imitation. P1 and P2 reject global counts alone but leave local lexical association open. On C, strict gain without a reference repeat anywhere is +1.67 [0.42, 2.92] pp over 400 episodes, opposing necessity of repetition even though effects concentrate on repeats. History-adapter exposure remains open. The next experiment is the fixed E sign test and one compact conditional interaction with control, then O and G regardless of sign."""
    with (F/'IDEAS.md').open('a') as a:a.write('\n## P2 review · '+t+'\n\n'+text+'\n')
    with (F/'DECISIONS.jsonl').open('a') as a:a.write(dump(dict(utc=t,phase='P2 review',evidence=text,charged=9828,remaining=50172,planned=32612,next='E,M,O,G'))+'\n')
    v=focus(F/'C_effects.csv',['Y_T-D','Y_T_kind-D'],490,.975)+focus(F/'P1_probe.csv',['deltaS','deltaNC'],127,.95)
    put(F/'precision.json',dict(utc=t,normal_approximation=v,support={c:len(eligible(c)) for c in ('P1','M')},strata_sha=digest(F/'STRATA.md')),True)
    print(v)

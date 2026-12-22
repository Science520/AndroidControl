"""Reconcile public totals and the locked phase decisions. No individual output is needed."""
import csv,json,math,statistics,itertools
from pathlib import Path
from collections import Counter,defaultdict
W=Path(__file__).resolve().parent
def rows(name):
    with (W/name).open()as f:return list(csv.DictReader(f))
def read(name):return json.loads((W/name).read_bytes())
def near(a,b):assert math.isclose(a,float(b),abs_tol=1e-7),(a,b)
def interval(v):
    assert len(v)==10
    m=statistics.mean(v);d=2.2621571628540993*statistics.stdev(v)/math.sqrt(10)
    return m,m-d,m+d
def audit():
    b=rows('B_counts.csv')
    c=rows('C_counts.csv')
    assert sum(int(v['n']) for v in b)==63560 and sum(int(v['n']) for v in c)==186470
    assert len({(x['panel'],x['cell'],x['seed'],x['arm']) for x in c})==len(c)
    for st,xs in [('B',b),('C',c)]:
        def merged(items):
            g=defaultdict(Counter)
            for x in items:
                assert sum(int(x[k])for k in ('I','W','Y'))==int(x['n'])
                g[x['panel'],x['seed'],x['arm'],x['cell']].update({k:int(x[k]) for k in ('n','I','M','extra','Y','A','wait','status','tokens')})
            return g
        assert merged(xs)==merged(rows(st+'_gating.csv'))
    data={(x['arm'],int(x['seed']),int(x['cell'][1:])):x for x in c if x['panel']=='Q'}
    seeds=range(5106,5116)
    arms=['complete','deletion','insertion','both','sham']
    assert len(data)==600
    for a,s,j in itertools.product(arms,seeds,range(1,13)):
        assert int(data[a,s,j]['n'])==(230 if j==10 else 285)
    def rate(a,i,g,m):
        return statistics.mean(100*int(data[a,i,j][m])/int(data[a,i,j]['n']) for j in g)
    def delta(a,g,m,r=1,b='complete'):
        return [rate(a,s,g,m)-r*rate(b,s,g,m) for s in seeds]
    primary={'1a':delta('insertion',[6],'extra'),'1b':delta('insertion',[3,4],'M',.5),'1c':delta('deletion',[6,7],'extra',.5)}
    for i in range(8,12):primary['2_Q'+str(i)]=delta('both',[i],'extra' if i<10 else 'M',.5)
    for a in arms[2:]:primary['3_'+a]=delta(a,[1,2],'Y')
    d=read('decision8.json')
    for tag,g,m in [('del',[3,4,5],'M'),('ins',[6,7],'extra')]:
        primary['sham_'+tag]=delta('sham',g,m)
        primary['half_'+tag]=delta('sham',g,m,.5)
    tab={x['test']:x for x in rows('C_paired.csv')}
    assert set(primary)==set(tab)
    for k,v in primary.items():
        for field,num in zip(['pp','lo','hi'],interval(v)):near(num,tab[k][field])
        p=sum(abs(sum(u*z for u,z in zip(v,sign)))>=abs(sum(v))-1e-8 for sign in itertools.product([-1,1],repeat=10))/1024
        near(p,tab[k]['sign'])
    for group in ['1','2']:
        keys=sorted([k for k in tab if k.startswith(group)],key=lambda k:float(tab[k]['p']))
        prev=0
        for idx,k in enumerate(keys):
            prev=max(prev,min(1,(len(keys)-idx)*float(tab[k]['p'])))
            near(prev,tab[k]['holm'])
    assert d['sham_confounded'] and statistics.mean(primary['half_del'])<0 and interval(primary['sham_del'])[2]<0
    assert d['preservation'] and all(min(float(tab['3_'+a][k]) for k in ('lo','template_lo'))>-1.25 for a in arms[2:])
    assert not d['partial_informative'] and not d['transfer'] and not d['coverage']
    assert sum(x['passed']=='False' for x in rows('C_capability.csv'))==5
    for seed in (413,414):
        checks=read(f'D_{seed}.json')
        assert sum(x['n'] for x in checks)==1200
        assert all(not x['passed'] and x['hits']/x['clicks']<.3 and x['agreement']/x['n']<.475 for x in checks)
    costs=read('D_decision.json')['costs']
    r=read('restoration8.json')
    hours=sum(a[2] for a in costs.values())
    near(hours,r['gpu_hours'])
    assert r['verified']==sum(x['receipts']for x in r['cards'])==82
    assert all(x['unassigned_zero']==0 and x['monitor_ok']==x['monitor_total'] for x in r['cards'])
    assert sum(v[0]for v in costs.values())==252430 and sum(v[1] for v in costs.values())==186600
    assert hours+181.83<=274 and 899674+252430<=1216000 and 796208+186600<=1110000
    print('Public reconciliation passed. 14 contrasts, 82 receipts, 252430 generations, 186600 exposures.',round(hours,6))
    return delta
if __name__=='__main__':audit()

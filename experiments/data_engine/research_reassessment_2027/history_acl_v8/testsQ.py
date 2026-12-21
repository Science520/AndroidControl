from analyzeQ import *
from batchesQ import blocks
import analyzeQ
from collections import Counter
def check():
    p=read(Q/'Cprimary');r=read(Q/'Cdual')
    assert len(p)==3397 and len(r)==3951 and p==r[:len(p)]
    assert Counter(z['folder']for z in r)==dict(Q=3365,dev=32,R=554)
    assert {v['cell']for v in r[len(p):]}=={'Q3','Q7'}
    for n in (len(p),len(r)):
        assert [i for a,b,m in blocks(n) for i in range(a,b)]==list(range(n))
        assert all((b-a)%m==0 for a,b,m in blocks(n))
    assert blocks(3951)[:2]==blocks(3397)
    # Exercise analysis in an isolated directory using indices and fabricated outcomes only.
    dest=Q/'synthetic';dest.mkdir(exist_ok=True)
    analyzeQ.W=dest
    tables=[]
    for arm in ('complete','deletion','both','insertion','sham'):
        cases=p if arm in ('complete','deletion') else r
        base=pd.DataFrame([(z['cell'],z['folder'],z['i'])for z in cases],columns=['cell','panel','i'])
        for s in range(5106,5116):
            miss=((base.index+s)%17==0)&(arm=='complete')
            tables.append(base.assign(arm=arm,seed=s,M=miss.astype(int),extra=0,I=miss.astype(int),Y=1-miss.astype(int),A=1,click=True,free=0,free_extra=0,wait=0,status=0,tokens=1,wrong=0))
    summarize('C',pd.concat(tables,ignore_index=True))
    y=read(dest/'decision8.json')
    assert y['partial_informative'] and y['2_Q10']=='negative' and not y['transfer']
    print('OK two shared blocks, two secondary blocks, synthetic analysis')
if __name__=='__main__':check()

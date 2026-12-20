"""Exercise the analysis in memory with synthetic flags, never export estimates."""
import analyze as a
from design7 import *
import numpy as np
import pandas as pd
def main():
    a.save=lambda *_:None
    rows=[]
    def add(s,c,suite,group):
        p,cells=SUITES[suite]
        for cell in cells:
            rows.extend((s,c,group,p,cell,i) for i in range(277 if p=='R' else 562))
        if group=='train':
            rows.extend((s,c,group,'dev',cell,i) for i in range(16) for cell in ['Heeb','Hkeb'])
    for seed in range(5101,5111):
        for c in ['all_four','fixed']:add(seed,c,'bridge' if seed==5101 else 'missing','field')
        if seed<=5105:
            for c in ['complete','match','mismatch']:add(seed,c,'extra','extra')
    for seed in range(5106,5116):
        for c in ARMS:add(seed,c,'baseline' if c=='complete' else 'standard','train')
    x=pd.DataFrame(rows,columns=['seed','arm','phase','panel','cell','i'])
    for k in a.metrics:x[k]=0
    x['click']=True
    x.loc[x.arm=='complete','M']=1
    z,est,*_=a.analyze(x,a.olddata())
    assert z['joint'] and len(est)==84
    assert not a.decision(dict(pp=-1,p=.05),dict(lo=-2,hi=0),.01)['joint']
    print('synthetic in-memory pipeline passed',len(x),len(est))
if __name__=='__main__':main()

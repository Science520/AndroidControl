"""Reproduce percentile bounds exactly from sanitized draws. No third-party dependencies."""
import csv,math
from pathlib import Path
D=Path(__file__).resolve().parent
def percentile(a,p):
    x=(len(a)-1)*p
    i=int(x);return a[i]+(a[i+1]-a[i])*(x-i)
def check(c):
    with (D/'ablation_bootstrap.csv').open() as f:
        r=[x for x in csv.DictReader(f) if x['cohort']==c]
    with (D/(c+'_effects.csv')).open() as f:
        u={x['metric']:x for x in csv.DictReader(f) if x['group']=='all'}
    for metric,a,b in [('Y_T-D',1,0),('Y_T_kind-D',0,1),('Y_T_kind-T',-1,1)]:
        y=[]
        for x in r:
            assert int(x['denominator'])==int(u[metric]['n'])*int(u[metric]['policies'])
            v=100*(a*int(x['action_sum'])+b*int(x['kind_sum']))/int(x['denominator'])
            y.extend([v]*int(x['multiplicity']))
        y.sort()
        assert len(y)==20000
        for col,t in zip(['adjlo','lo','hi','adjhi'],[.0125,.025,.975,.9875]):
            assert abs(percentile(y,t)-float(u[metric][col]))<1e-8
    print(c,'verified 12 interval endpoints from 20,000 paired episode draws')
if __name__=='__main__':
    for c in 'CEOG':check(c)

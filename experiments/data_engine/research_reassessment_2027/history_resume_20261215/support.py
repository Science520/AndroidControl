"""After selection only. Audit launch support without using it in selection or prompts."""
from experiment import cases,PRIVATE
from protocol import *
from collections import Counter
p=PRIVATE/'cohort.json'
assert digest(p)=='8c361e4d50aed106ff14b13c18351fa0861fd4b0895c1ac02f7788790cd1ce1f'
s={'cohort_sha256':digest(p)}
for k in ['dev','confirm']:
    v=cases(k)
    s[k]={label:dict(Counter(x['target']['action'] for x in v if bool(x['step_id'])==flag))
          for label,flag in [('start',False),('later',True)]}
    s[k]['max_cut']=max(x['step_id'] for x in v)
print(s)
save(HERE/'support.json',s)


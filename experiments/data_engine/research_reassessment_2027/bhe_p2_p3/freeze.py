from grid import *
from contrasts import tests
def freeze(lock):
    assert not (D/'production').exists()
    assert len(tests())==14 and (D/'test.log').read_text().strip()=='ok'
    code={f.name:digest(f) for f in B.iterdir() if f.suffix=='.py' or f.name=='protocol.md'}
    files={f:digest(D/f) for f in 'sources cases references flow models exposure group selection pins normalized_disjoint assignment.json control.py launch.py'.split()+[m+ext for m in MODELS for ext in (".inputs",".batch")]}
    stops=dict(q=[151645,151643],t=[151645],e=[1,106,50],g=[151329,151336,151338,151348])
    totals={};schedule={};versions={}
    for m in MODELS:
        dat=read(D/(m+'.inputs'));versions[m]=dat['versions']
        schedule[m]={}
        for stage in ['smoke','production']:
            plan=plans(m,dat['panels'],stage)
            schedule[m][stage]=sha(dump(plan))
            n=sum(len(plan[j]['ix']) for _,a,j,h in expected(m,5116,plan,stage))
            if stage=='production':totals[m]=n*len(seeds(m))
            else:assert n==288
    assert sum(totals.values())==239784,totals
    pin=dict(code=code,run=RUN,dated=stamp(),expected=totals,smoke_per_model=288,family_slots=tests(),versions=versions)
    put(D/lock,dict(pin,inputs=files,schedule=schedule,stops=stops))
    put(O/lock,dict(pin,private_commitment=digest(D/lock)))
    log('frozen',totals)
if __name__=='__main__':freeze(sys.argv[1])

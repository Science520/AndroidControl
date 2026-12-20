"""Derive the resource-only variants without editing the locked versions."""
from pathlib import Path
W=Path(__file__).resolve().parent
def variant(src,dst,changes):
    code=(W/src).read_text()
    for a,b in changes:
        assert code.count(a)==1,(src,a)
        code=code.replace(a,b)
    compile(code,dst,'exec')
    (W/dst).write_text(code)
if __name__=='__main__':
    variant('guard4.py','wide_guard.py',[
        ("assert len(report['gpus_never_reserved'])>=1","""used={j['gpu_index'] for j in sp['jobs']}
    assert len(used)==len(sp['jobs']) and used <= set(sp['allowed_gpu_indices'])
    assert set(report['gpus_ever_reserved']) <= used
    assert set(report['gpus_never_reserved'])==set(range(4))-set(report['gpus_ever_reserved'])
    if read(l/'result.json')['all_jobs_succeeded']:
        assert set(report['gpus_ever_reserved'])==used""")])
    variant('flow4.py','wide_flow.py',[
        ('from guard4 import *','from wide_guard import *'),
        ("pre(Q,'entry')","pre(Q,'wide_entry')"),
        ("assert len(sp['jobs'])<=3 and sp['allowed_gpu_indices']==[0,1,2]","""indices=[j['gpu_index'] for j in sp['jobs']]
            assert 1<=len(set(indices))==len(indices)==sp['max_parallel']<=4
            assert set(indices)<=set(sp['allowed_gpu_indices'])
            assert sp['allowed_gpu_indices'] in ([0,1,2],[0,1,2,3])"""),
        ('(0,r,500000),(1,e,500000),(2,h,120)','(0,r,499600),(1,e,500000),(2,h,116.5)')])
    variant('dispatch5.py','wide_dispatch.py',[
        ('from flow4 import *','from wide_flow import *\nimport copy'),
        ("sp.update(allowed_gpu_indices=[0,1,2]","""assert 1<=len({t['gpu'] for t in plans})==len(plans)<=4
    assert all(0<=t['gpu']<=3 for t in plans)
    if len(plans)==4:sp['jobs'].append(copy.deepcopy(sp['jobs'][0]))
    sp.update(allowed_gpu_indices=[0,1,2,3]"""),
        ("'common4.py','allocation5.py'","'FOUR_GPU.md','wide_dispatch.py','wide_flow.py','wide_guard.py','wide_route.py','wide_batch.py','wide_supp.py','common4.py','allocation5.py'")])
    variant('route5.py','wide_route.py',[
        ('from dispatch5 import *','from wide_dispatch import *'),
        ("        p=d/job\n","""        if not t['n']:
            assert t['base']=='s' and sum(1 for _ in records(d/job/'outputs'))==t['r']
            continue
        p=d/job
""")])
    variant('supp.py','wide_supp.py',[
        ("d=Q/f'{ph}-1';gdev", "d=Q/('qfit3-1' if ph=='exword0' else f'{ph}-1');gdev"),
        ("        for x,(h,ids,text)", """        if ph=='exword0' and t['base']!='s':continue
        if ph=='exword0':assert t['inference']==str(Q/'words0')
        for x,(h,ids,text)""")])

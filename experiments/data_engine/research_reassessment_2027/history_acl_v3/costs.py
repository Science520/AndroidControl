"""Read-only v5 receipt checks and phase costs. Never request or restore a lease here."""
from protocol3 import *
from inference import table
from lease_review import coverage
from cycle import budget_used,completed,finished
from driver import check_health
def totals():
    assert check_health()==(True,0) and budget_used()==completed()==42440
    result=[];total=0
    for ph in ('P1','P2','E','M','O','G'):
        d=proof(ph);k=read(d/'launch.json')['attempt'];v=read(d/'audit.json')
        assert v['verified'] and v['success'] and v['post_checks']==3 and not v['remaining'] and len(policies(ph))==v['receipts']
        assert not any(w['unreserved_zero'] or w['unreserved_stopped'] or w['v5_identity_context_faults'] or w['foreign'] for w in v['gpus'])
        assert read(d/'after.json')['watch_uuid_match'] and all(read(d/x)['verified'] for x in ('verify.json','fresh.json'))
        assert count(ph)==finished(d)==read(d/'launch.json')['requested']
        seconds=sum(j['runtime_seconds'] for j in v['jobs'])
        total+=seconds
        result.append(dict(phase=ph,attempt=k,episodes=len(read(P/f'{cohort(ph)}.cases')),policies=len(policies(ph)),requested=count(ph),stored=finished(d),fixtures=len(policies(ph))*fixture(ph),kind='prefix' if ph in PROBES else 'generation',gpu_seconds=round(seconds,2),peak_MiB=max(j['peak_gpu_memory_mib'] for j in v['jobs']),receipts=v['receipts'],coverage_gap=v['max_witness_gap'],lease_gap=v['max_v5_gap'],audit_sha256=digest(d/'audit.json')))
    v=dict(charged=budget_used(),stored=completed(),generations=sum(x['stored'] for x in result if x['kind']=='generation'),prefix_total=sum(x['stored'] for x in result if x['kind']=='prefix'),fixtures=sum(x['fixtures'] for x in result),gpu_seconds=round(total,2),gpu_hours=round(total/3600,6),receipts=sum(x['receipts'] for x in result),peak_MiB=max(x['peak_MiB'] for x in result),training=0,retries=0,budget=60000)
    assert v['receipts']==17 and v['fixtures']==54 and v['generations']==23450
    table('costs.csv',result);put(F/'cost.json',v,True)
    print(v);return v
def audit(last=False):
    v=totals()
    r=coverage()
    assert len(r['jobs'])==17 and all(x['unassigned_zero']==0 and x['monitor_ok']==x['monitor_total'] for x in r['cards'])
    if last:
        table('coverage.csv',[{k:v for k,v in x.items() if k!='uuid'} for x in r['cards']])
        put(P/'witness_summary.json',r,True)
    table('handoffs.csv',r['jobs'])
    return v,r
if __name__=='__main__':audit()

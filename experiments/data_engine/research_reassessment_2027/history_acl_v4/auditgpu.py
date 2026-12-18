from guard4 import *
from flow4 import totals,stop
from estimates import write
def main():
    assert not stop.exists()
    pre(Q,'author_final')
    v=coverage()
    put(Q/'observed.json',v)
    out=[];b=totals()
    for name,(r,t,h,ok) in b.items():
        d=Q/name
        assert ok
        z=read(d/'audit.json')
        assert z['success'] and z['verified'] and z['receipts']==len(z['jobs'])
        for j,task in read(d/'launch.json')['tasks'].items():
            m=d/j
            train=read(m/'fit.json') if task['n'] else {}
            gen=read(m/'generation.json')
            assert train.get('exposures',0)==task['n'] and gen['r']==task['r']
            assert sum(1 for _ in (m/'outputs').open())==task['r']
            a,=[x for x in v['jobs'] if x['job']==j]
            out.append(dict(phase=name.split('-')[0],seed=task['seed'],coupling=task['c'],card=a['gpu'],train=task['n'],training_seconds=train.get('seconds',0),updates=train.get('steps',0),generated=task['r'],generation_seconds=gen['seconds'],wall=a['seconds'],peak_mib=a['peak'],allocated_hours=h/len(z['jobs']),seconds_to_active=a['exit_to_active'],seconds_to_receipt=a['exit_to_receipt'],loading_zero=a['loading_zero'],during_zero=a['during_zero'],release_zero=a['release_zero']))
    st=read(Q/'status.json')
    assert sum(x['generated'] for x in out)==st['charged_sequences']==165960
    assert sum(x['train'] for x in out)==st['training_exposures']==75214
    assert len(out)==41 and len(b)==15
    write(W/'costs.csv',out)
    write(W/'coverage.csv',[{k:v for k,v in row.items() if k!='uuid'} for row in v['cards']])
    checks=read(Q/'author_final.json')
    samples=[[c['util_pct'] for c in s['cards']] for s in checks['samples']]
    print('coverage',v['max_gap'],v['over5'],samples)
    print('unleased',sum(r['unassigned_zero'] for r in v['cards']))
    print('checks',checks['watch_next'],len(out))
    put(W/'cost.json',dict(charged=st['charged_sequences'],exposures=st['training_exposures'],gpu_hours=st['gpu_hours'],receipts=len(out),leases=len(b),max_gap=v['max_gap'],gaps_above_five=v['over5'],final_checks=samples,monitor=checks['watch_uuid_match'],pending=st['active_leases'],healthy=st['holders_ok']),False)
if __name__=='__main__':main()

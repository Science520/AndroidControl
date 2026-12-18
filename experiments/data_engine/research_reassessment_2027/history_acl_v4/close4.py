"""Verify a terminal state once. Only stop this experiment's own read-only witness."""
from flow4 import *
import math,zipfile
def close():
    assert not stop.exists()
    assert not (Q/'finish.json').exists()
    s=read(status)
    assert time.time()-s['heartbeat_unix']<15 and s['state']=='PREPARING' and s['active_leases']==0 and s['holders_ok'] and s['cleanup_verified']
    assert all(r[3] for r in totals().values()) and len(totals())==15
    assert read(W/'second.json')['raw']==153912 and read(Q/'tables.ok')['repair']==digest(W/'repair4.py')
    assert read(W/'package_check.json')['sha256']==digest(W/'anonymous.zip')
    assert read(W/'package_check.json')['verified'] and read(W/'paper_check.json')['conclusion']<=8
    with zipfile.ZipFile(W/'anonymous.zip') as z:assert z.read('paper/main.pdf')==(W/'paper/main.pdf').read_bytes()
    for name in ['TRAIN_LOCK','EVAL_LOCK']:
        a=read(W/(name+'.json'))
        for f,h in a['hashes'].items():
            if f=='DECISIONS.jsonl':
                assert hashlib.sha256(b''.join((W/f).read_bytes().splitlines(keepends=True)[:2])).hexdigest()==h
            else:assert digest(W/f)==h,f
    assert all((W/f).is_file() for f in ['AI_USE.md','REVIEW.md','DECISION.md','GPU_AUDIT.md','README.md','REPORT.md','LEDGER.csv','paper/main.pdf','READINESS.md','RESPONSIBLE_NLP.md'])
    assert all(read(p)['ok'] for p in Q.glob('dispatch.*.done')) and len(list(Q.glob('dispatch.*.done')))==15
    assert check_health()==(True,0)
    pre(Q,'closing')
    append(W/'DECISIONS.jsonl',dict(record='All development and matched fit gates passed. CPU route failed on a supplementary join after generation. Existing Np responses were rejoined by seed, episode and condition. Unchanged core estimates and full second scoring verified. No calibration, retries or new jobs. LONG-READY FOR HUMAN REVIEW.'))
    put(Q/'finish.json',dict(state='DONE'),True)
    for _ in range(80):
        s=read(status)
        if s['state']=='DONE':break
        time.sleep(1)
    assert s['state']=='DONE' and not s['active_leases'] and s['cleanup_verified'] and s['holders_ok']
    assert check_health()==(True,0)
    m=read(Q/'terminal.json')
    assert m['no_remaining_leases'] and m['all_workers_supervised'] and m['watch_uuid_match'] and not m['foreign']
    snap=[[x['util_pct'] for x in a['cards']] for a in m['samples']]
    print('terminal',snap)
    put(Q/'witness.stop','DONE\n',True)
    last=read(W/'cost.json')
    put(W/'final.json',dict(state='DONE',verdict='LONG-READY FOR HUMAN REVIEW',cost=last,terminal=snap,watch_healthy=True,training_lock=digest(W/'TRAIN_LOCK.json'),evaluation_lock=digest(W/'EVAL_LOCK.json'),paper=digest(W/'paper/main.pdf'),archive=digest(W/'anonymous.zip'),route_exit=1,repair_verified=True,recovery_required=False),True)
if __name__=='__main__':close()

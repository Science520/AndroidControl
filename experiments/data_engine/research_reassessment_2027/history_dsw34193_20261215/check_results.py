"""Read-only CPU verification for this completed study. No CUDA calls or new inference."""
import csv, re, json, hashlib
from pathlib import Path
from health import read, records, n, j
root=n.parents[3]
h=n.parent/'history_resume_20261215'
def digest(p):
    with Path(p).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def rows(name):
    with (n/name).open(newline='') as f:
        return list(csv.DictReader(f))
def main():
    assert __debug__ and read(j/'follow.exit')==read(j/'cpu.exit')==0
    assert (h/'cpu_tests.txt').read_bytes()==(j/'cpu_tests.txt').read_bytes()
    gate=read(j/'confirm.gate.json')
    assert gate['decision']=='GO' and gate['pilot']['estimate']['sum']>0
    assert gate['pilot']['utc']<gate['full']['utc']<gate['at']
    assert (j/'confirm.decision').read_text().strip()=='GO'
    assert not (h/'outputs/detail').exists()
    timings=rows('timing.csv')
    gpu=rows('gpu.csv')
    handoff=rows('handoff.csv')
    assert len(gpu)==12 and len(handoff)==len(timings)==9
    prev=0
    total=files=0
    for phase,count,delta in [('pilot',1106,52),('full',553,178),('confirm',10000,0)]:
        a=j/phase
        cert=read(j/(phase+'.valid'))
        if phase!='confirm': assert gate[phase]==cert
        assert read(a/'wrapper.exit')==read(a/'driver.exit')==0
        assert digest(a/'checksums.json')==cert['receipt']
        assert digest(n/(phase+'_scores.json'))==cert['scored']==digest(h/'outputs'/phase/'scores.json')
        assert cert['estimate']['sum']==delta and cert['estimate']['defined_draws']==10000
        checks=read(a/'checksums.json')
        for f,d in checks.items():
            assert digest(root/f)==d
            files+=1
        l=root/(a/'lease').read_text().strip()
        jobs=read(l/'result.json')['jobs']
        assert prev<min(x['started'] for x in jobs)<=max(x['ended'] for x in jobs)<cert['utc']
        prev=cert['utc']
        if phase=='confirm':assert gate['at']<min(x['started'] for x in jobs)
        for evidence in [a/'fresh.json',a/'end-verify.json',l/'restoration_report.json',l/'history-verification.json']:
            v=read(evidence)
            assert v['verified'] and not v['anomalies'] and not v['outstanding_suspensions']
        r=read(l/'restoration_report.json')
        assert r['holder_parent_unchanged'] and r['v3_inspect_passed'] and r['suspension_intents']==r['verified_resume_receipts']==3
        for job in jobs:
            i=job['gpu_index']
            assert job['exit_code']==0 and not job['timed_out']
            seed=str(20261125+i)
            assert job['name']==phase+'_'+seed
            t,=[z for z in timings if z['phase']==phase and z['seed']==seed]
            b,=[z for z in handoff if z['job']==job['name']]
            assert 0<=float(b['from_single_context_s'])<=6.001 and float(t['runtime_s'])==job['runtime_seconds']
            dest=h/'outputs'/phase/(seed+'.jsonl')
            with dest.open('rb') as f:
                assert sum(1 for line in f if line.endswith(b'\n'))==int(t['predictions'])==count
            total+=count
        print(phase,3*count,'records,',len(checks),'digests verified')
    assert total==34977 and files==77
    add=read(n/'additive.json')
    assert add['full_minus_u']['sum']==add['r_minus_u']['sum']+add['full_minus_r']['sum']==230
    for i in range(3):
        assert abs(add['full_minus_u']['per_seed'][i]-add['r_minus_u']['per_seed'][i]-add['full_minus_r']['per_seed'][i])<0.00003
    for x in rows('cells.csv'):
        assert abs(100*int(x['count'])/int(x['predictions'])-float(x['pct_or_points']))<0.00001
    for x in rows('contrasts.csv'):
        assert abs(100*int(x['count'])/int(x['predictions'])-float(x['pct_or_points']))<0.00001
    for x in rows('launch_transitions.csv'):
        assert int(x['gains'])-int(x['losses'])==int(x['count'])
    s=read(n/'witness_summary.json')
    w=list(records(j/'witness.jsonl'))
    assert len(w)==s['count'] and all(x['supervisor'] and x['original'] for x in w)
    for i,r in enumerate(s['cards']):
        c=[x['cards'][i] for x in w]
        assert all(x['sup'] and x['ctx'] and x['i']==i for x in c)
        free=[x for x in c if not x['job']]
        assert len(free)==r['free'] and all(x['u']>0 and x['contexts']==1 and x['st'] not in ('T','t',None,'Z') for x in free)
        assert sum(int(x['verified_running']) for x in gpu if int(x['index'])==i)==[42,10,45,1872][i]
    live=read(n/'live.json')
    assert live['watch_uuid_match'] and live['all_workers_supervised'] and live['no_remaining_leases']
    assert all(c['util_pct']>0 for t in live['samples'] for c in t['cards'])
    for f in n.glob('*.md'):
        assert all((n/x).is_file() for x in re.findall(r'\]\(([^)]+)\)',f.read_text()))
    assert (n/'history.pdf').read_bytes().startswith(b'%PDF-')
    assert (n/'history.png').read_bytes().startswith(b'\x89PNG')
    print('PASS',total,'generations,',files,'phase file records,',len(w),'samples per card, tables and links')
if __name__=='__main__':main()

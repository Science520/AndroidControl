"""Read-only status, with no partial scientific outcome disclosure."""
import subprocess,time,datetime,json
from pathlib import Path
W=Path(__file__).resolve().parent
Q=W/'private';A=W.parent/'history_acl_v5_closedloop/private'
def read(p):return json.loads(p.read_bytes())
print(datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),flush=True)
subprocess.run(['nvidia-smi','--query-gpu=index,utilization.gpu,memory.used','--format=csv,noheader'],check=False)
print('v5 offline',read(W.parent/'history_acl_v5/private/status.json')['state'])
f=A/'live-5102/episodes.json'
if not f.exists():f=A/'dual5102/gpu2/private/live-5102/episodes.json'
if f.exists():print('AndroidWorld 5102',len(read(f)),'/16')
print('AndroidWorld restoration file',(A/'holder-after-5102.json').exists())
for n in ('driver.log','flow.log'):
    if (Q/n).exists():
        lines=(Q/n).read_text().splitlines()
        if lines:print(n,lines[-1])
if (Q/'status.json').exists():
    t=read(Q/'status.json')
    print(t['state'],t['phase'],'heartbeat',round(time.time()-t['heartbeat_unix']),'s','holders OK',t['holders_ok'])
    print('exposures reserved',t['training_exposures'],'/210000, generations reserved',t['charged_sequences'],'/195782, GPU hours inc. reserve',round(t['gpu_hours'],2))
    audits=[read(p) for p in Q.glob('*-1/audit.json')]
    print('handoffs verified',sum(m['receipts'] for m in audits if m['verified']),'/70')
if (Q/'driver.exit').exists():print('driver exit',(Q/'driver.exit').read_text().strip())
print('final report present',(W/'FINAL.md').is_file())
if (Q/'status.json').exists() and t['state']=='RUNNING':
    d=Q/t['phase']
    if (d/'lease').is_file():
        jobs=W.parents[3]/(d/'lease').read_text().strip()/'jobs'
        for p in sorted(jobs.glob('acl7_*.log')):
            with p.open('rb') as f:
                f.seek(max(0,p.stat().st_size-16000))
                v=f.read().decode(errors='replace').splitlines()
            lines=[s[:120] for s in v if any(a in s for a in ('Z generated ','Z loaded ','Z rows ','Z finished '))]
            print(p.stem, lines[-1] if lines else 'startup, see controller logs')

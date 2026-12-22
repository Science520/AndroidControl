"""Read-only status, no output parsing or access to test data."""
from pathlib import Path
import json,time,datetime,re
p=Path(__file__).resolve().parent/'private'
def read(f):return json.loads(f.read_bytes())
def last(f):
    with f.open('rb')as h:
        h.seek(max(0,f.stat().st_size-65536));return json.loads(h.read().splitlines()[-1])
def count(f):
    if not f.exists():return 0
    with f.open('rb')as h:return sum(b.count(b'\n') for b in iter(lambda:h.read(1<<20),b''))
print(datetime.datetime.now(datetime.timezone.utc).isoformat())
s=read(p/'status.json')
if s['state']=='DONE':print('Terminal snapshot. The witness stopped after closure. Use nvidia-smi for current utilization.')
print(s['state'],s['phase'],'heartbeat age',int(time.time()-s['heartbeat_unix']),'s','active leases',s['active_leases'])
w=last(p/'witness.jsonl')
print('Last witness sample age',int(time.time()-w['at']),'s')
for c in w['cards']:
    print('GPU',c['i'],str(c['u'])+'%',c['job'] or 'holder')
ledger={}
for x in map(json.loads,(p/'budget.jsonl').read_text().splitlines()):
    ledger.setdefault(x['name'],{}).update(x)
for stage in 'bcd':
    runs=[v for k,v in ledger.items() if k.startswith(stage)]
    print(stage.upper(),'settled waves',sum('actual'in v for v in runs),'exposures charged or reserved',sum(v['train']for v in runs),'generations charged or reserved',sum(v['req']for v in runs),'GPU h settled',round(sum(v.get('actual',0)for v in runs),3))
    for x in runs:
        if 'actual'in x:continue
        d=p/x['name']
        for j,t in read(d/'launch.json')['tasks'].items():
            seen=count(d/j/'exposures')
            # Open trace files may be invisible to other clients until close.
            f=p.parents[4]/(d/'lease').read_text().strip()/'jobs'/(j+'.log')
            if t['n'] and f.exists():
                ticks=re.findall(rb' rows (\d+) of ',f.read_bytes())
                if ticks:seen=max(seen,int(ticks[-1]))
            print(j,'train',seen,'/',t['n'],'generated',count(d/j/'outputs'),'/',t['r'])
print('Verified holder receipts',sum(read(f)['receipts']for f in p.glob('*-*/audit.json')))
for name in ('driver.exit','driverQ.exit','live.exit','review/A.exit','review/B.exit','review/C.exit','review/D.exit'):
    if (p/name).exists():print(name+(' (pre-recovery client)' if name=='driverQ.exit' and (p/'live.exit').exists() else ''),(p/name).read_text().strip())

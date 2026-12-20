"""Read the original GPU witness and the active training lease, even after an AVD exit."""
import datetime as dt
import json,re,time,subprocess
from pathlib import Path
A=Path(__file__).resolve().parent
V=A.parent/'history_acl_v5'/'private'
ROOT=A.parents[3]
def read(p):return json.loads(p.read_bytes())
def tail(p,sz=8192):
    with p.open('rb') as f:
        f.seek(max(0,p.stat().st_size-sz))
        return f.read().decode(errors='replace')
def local(t):
    return dt.datetime.fromtimestamp(t,dt.timezone(dt.timedelta(hours=8))).strftime('%m-%d %H:%M')
def show():
    st=read(V/'status.json')
    print('v5',st['phase'],st['state'],'heartbeat age',round(time.time()-st['heartbeat_unix']),'s')
    tick=next(json.loads(s) for s in reversed(tail(V/'witness.jsonl').splitlines()) if s.startswith('{') and s.endswith('}'))
    if time.time()-tick['at']<10 and 'cards' in tick:
        for card in tick['cards']:
            assignment=card['job'] or ('holder' if card['ctx'] and card['st'] not in ('t','T','Z',None) else 'check holder')
            print('GPU',card['i'],str(card['u'])+'%',assignment)
    else:
        print('Witness ended or stale. Current nvidia-smi values')
        subprocess.run(['nvidia-smi','--query-gpu=index,utilization.gpu,memory.used','--format=csv,noheader'],timeout=10)
    fits=0
    for f in V.glob('qfit*-1/launch.json'):
        for job,t in read(f)['tasks'].items():
            fits+=int(t['base']=='q' and (f.parent/job/'checked.json').is_file())
    print('9B audited fits',fits,'/ 10')
    leases=[read(p) for p in V.glob('*-*/audit.json')]
    print('Verified handoffs',sum(a['receipts'] for a in leases if a['verified']))
    if (V/'wide.exit').exists():
        print('Four-card queue exit',(V/'wide.exit').read_text().strip())
    elif (V/'wide.armed').exists():
        print('Four-card queue',tail(V/'wide.log').splitlines()[-1][:140])
        if (V/'CANCEL_WIDE').exists():print('Cancellation requested')
    phase=V/st['phase']
    if (phase/'lease').exists():
        lease=ROOT/(phase/'lease').read_text().strip()
        for p in sorted((lease/'jobs').glob('*.log')):
            if not p.stat().st_size:continue
            lines=tail(p).splitlines()
            print(p.stem,lines[-1][:108])
            step=re.search(r'(\S+Z) rows (\d+) of (\d+) [^ ]+ ([0-9.]+)$',lines[-1])
            if step and st['phase'].startswith('qfit'):
                ts,n,total,secs=step.groups()
                end=dt.datetime.fromisoformat(ts.replace('Z','+00:00')).timestamp()+float(secs)*(int(total)/int(n)-1)
                print('  Estimated fit end (UTC+8, before development checks)',local(end))
    passed=A.parent/'history_acl_v5'/'EVAL_LOCK_q.json'
    if passed.is_file():print('9B development gate',read(passed)['gate_passed'])
    if (V/'q.completed').exists():print('9B evaluation generation complete')
if __name__=='__main__':show()

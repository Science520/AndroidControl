"""Wait for a new receipt, health alert, named file or time limit. No process control."""
import json,sys,time,pathlib,subprocess
root=pathlib.Path(__file__).resolve().parent
p=root/'private'
prior={f: f.exists() for f in [p/v for v in sys.argv[2:]]}
end=time.time()+int(sys.argv[1])
while time.time()<end:
    if any(f.exists() and not x for f,x in prior.items()):break
    s=json.loads((p/'status.json').read_text())
    if s['state'] in ('BLOCKED','RECOVERY_REQUIRED','STOPPED','DONE') or time.time()-s['heartbeat_unix']>65:break
    if not s['holders_ok'] and time.time()-s['heartbeat_unix']<8:
        time.sleep(12)
        s=json.loads((p/'status.json').read_text())
        if not s['holders_ok']:break
    if (p/'cycle.log').exists() and 'Traceback' in (p/'cycle.log').read_text()[-480:]:break
    time.sleep(min(20,max(0,end-time.time())))
subprocess.run(['bash',root/'pulse.sh'])

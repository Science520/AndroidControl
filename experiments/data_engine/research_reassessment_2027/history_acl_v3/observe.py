"""Independent client of the status file, reading three distinct progressing heartbeats."""
from v3 import *
recent=[]
until=time.time()+90
while time.time()<until:
    f=P/'status.json'
    if f.exists():
        s=read(f);t=s['heartbeat_unix']
        assert s['driver_session']==SESSION
        if (not recent or t>recent[-1]) and time.time()-t<10 and s['holders_ok']:
            recent.append(t); log(s['state'],s['phase'],t)
        if len(recent)==3:
            assert all(0<b-a<15 for a,b in zip(recent,recent[1:]))
            put(P/'heartbeat_check.json',dict(observer=os.getpid(),times=recent))
            break
    time.sleep(1)
else:raise RuntimeError('no live controller')

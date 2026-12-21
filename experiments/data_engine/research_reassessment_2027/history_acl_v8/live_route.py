from wide_dispatch import *
from live_guard import check_health
import csv
def check():
    a=read(status)
    assert not stop.exists() and a['state'] not in ['BLOCKED','STOPPED','RECOVERY_REQUIRED','DONE'] and time.time()<deadline-21600
    assert time.time()-a['heartbeat_unix']<25
def run(ph,ps,timeout,extra=(),attempt=1):
    check()
    name=ph+'-'+str(attempt)
    f=Q/f'dispatch.{name}.json'
    if not f.exists():
        for k,h in read(W/'manifestRecovery.json').items():assert digest(W/k)==h
        launch(ph,ps,timeout,k=attempt,extra=list(extra)+[W/'manifestRecovery.json']+[W/k for k in read(W/'manifestRecovery.json')])
    else:assert list(read(f)['tasks'].values())==sorted(ps,key=lambda t:t['gpu'])
    while not (Q/(f.name+'.done')).exists():
        check();time.sleep(4)
    check()
    d=Q/name
    assert read(d/'audit.json')['success'] and read(d/'audit.json')['verified'] and check_health()==(True,0)
    return d

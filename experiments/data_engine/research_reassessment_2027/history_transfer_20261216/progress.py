"""Monitor phase through the next handoff. Never touch any generated rows."""
from design import *
import re
from monitor import records
def tail(path):
    with path.open('rb') as fp:
        fp.seek(max(0,path.stat().st_size-32768))
        return json.loads(next(x for x in reversed(fp.read().splitlines()) if x.endswith(b'}')))
def wait(ph,seconds):
    a=J/ph
    until=time.time()+seconds
    last=0
    while True:
        now=time.time()
        w=tail(J/'witness.jsonl')
        assert now-w['at']<5 and w['supervisor'] and w['age']<15
        assert all(c['ctx'] and c['sup'] and (c['job'] or c['st'] not in (None,'T','t','Z')) for c in w['cards'])
        if (a/'driver.exit').exists():
            log('driver',get(a/'driver.exit'))
            return
        if (a/'lease').exists():
            l=ROOT/(a/'lease').read_text().strip()
            if (l/'monitor.jsonl').exists() and (l/'monitor.jsonl').stat().st_size>0:
                m=tail(l/'monitor.jsonl')
                assert m['holder_parent_alive'] and m['heartbeat_age_seconds']<20
                for g in m['gpus']:
                    assert g['holder_worker']['alive'] and (g['lease_state']=='reserved_for_research' or g['holder_worker']['proc_state'] not in (None,'T','t','Z'))
                    assert all(c['attributed_to']!='unattributed' for c in g['cuda_processes'])
                ev=tail(l/'events.jsonl')['event']
                jobs=[]
                for f in sorted((l/'jobs').glob('*.log')):
                    data=f.read_text()
                    if 'Traceback (most recent call last)' in data or 'OutOfMemoryError' in data:
                        log('error in',f.name);return
                    p=re.findall(r'rows (\d+) of (\d+)',data)
                    jobs.append(p[-1] if p else 'load')
                if now-last>60 or now>=until or (l/'restoration_report.json').exists():
                    log(ph,ev,jobs,[(x['i'],x['st'],x['u'],x['mib']) for x in w['cards']])
                    last=now
                if (l/'restoration_report.json').exists():return
        if now>=until:return
        time.sleep(min(4,until-now))
if __name__=='__main__':wait(sys.argv[1],float(sys.argv[2]))

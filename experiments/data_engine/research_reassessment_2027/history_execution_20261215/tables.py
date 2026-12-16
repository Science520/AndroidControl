"""Generate masked local preflight tables and label historical estimates explicitly."""
import csv,json,datetime as dt,statistics,shutil
from pathlib import Path
d=Path(__file__).resolve().parent
p=d/'private'
h=d.parent/'history_resume_20261215'
def read(f): return json.loads(f.read_text())
def table(name,rows):
    with (d/name).open('x') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print(name,len(rows))
assert all(read(p/(k+'.exit'))==0 for k in ['cpu','baseline','observe'])
assert read(p/'preflight.exit')==1
assert all('device order changed' in (p/k).read_text() for k in ['preflight.log','recheck.log'])
data=list(map(json.loads,(p/'observations.jsonl').read_text().splitlines()))
assert len(data)==13
times=[dt.datetime.fromisoformat(x['at']) for x in data]
assert all(4<(b-a).total_seconds()<6 for a,b in zip(times,times[1:]))
assert all(x['matching_parents']==0 and x['ledger_entries']==0 and x['workers_visible']==[False]*4 for x in data)
rows=[]
for i in range(4):
    actual,={next(g['uuid'] for g in x['gpus'] if g['index']==i) for x in data}
    registered,={x['registered'][i] for x in data}
    assert actual not in data[0]['registered']
    util=[next(g['utilization'] for g in x['gpus'] if g['uuid']==actual) for x in data]
    ctx=[[g for g in x['gpu_processes'] if g['gpu_uuid']==actual] for x in data]
    assert all(len(z)==1 and z[0]['memory_mib']==73578 for z in ctx)
    assert len({z[0]['pid'] for z in ctx})==1
    rows.append(dict(index=i,registered=registered[:12]+'…',observed=actual[:12]+'…',jobs=0,samples=len(util),
        min_pct=min(util),median_pct=statistics.median(util),max_pct=max(util),zeros=util.count(0),telemetry_gaps=0,
        registered_worker_verified=0,context_mib=73578,final_worker='registered worker not visible',restoration='no suspension or lease'))
table('gpu_audit.csv',rows)
phases=[]
for phase,count,reason in [('pilot',1106,'device identity mismatch'),('full',553,'no valid pilot'),('confirm',10000,'no pilot estimate or completed Full')]:
    assert not (h/'outputs'/phase).exists()
    spec=read(h/'private'/f'{phase}_jobs.json')
    req=read(h/'private'/f'{phase}.json')
    assert len(req)==len({x['id'] for x in req})==count
    assert spec['max_parallel']==3 and len(spec['jobs'])==3 and all(j['memory_gib']==40 for j in spec['jobs'])
    assert [j['name'] for j in spec['jobs']]==[f'{phase}_{s}' for s in (20261125,20261126,20261127)]
    phases.append(dict(phase=phase,requests_per_seed=count,planned=count*3,generated=0,status=reason,lease='none',suspensions=0,restoration='not applicable',scores='unavailable',seconds='NA',peak_mib='NA'))
table('phases.csv',phases)
hist=read(h/'aggregate.json')
raw=[]
for a in ('D','N','I2'):
    r=hist['cells'][a]['later']
    z=r['accuracy']
    raw.append(dict(source='archive',arm=a,n=z['seed_steps'],correct=z['sum'],pct=z['pp'],low=z['ci'][0],high=z['ci'][1],
                    seed1=z['per_seed'][0],seed2=z['per_seed'][1],seed3=z['per_seed'][2],**{k:r[k]['sum'] for k in ('launch','wrong_click','wait','wrong_wait','invalid')}))
table('archived_baselines.csv',raw)
shutil.copyfile(h/'figure.pdf',d/'archived_baselines.pdf')

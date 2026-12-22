"""Aggregate telemetry only. Do not read generated actions or model scores."""
import json,time
from pathlib import Path
P=Path(__file__).resolve().parent/'private'
def read(f):return json.loads(f.read_bytes())
def tail(f):
    with f.open('rb') as fp:
        fp.seek(max(f.stat().st_size-8192,0))
        return json.loads(fp.read().splitlines()[-1])
def progress():
    a=read(P/'status.json')
    print('Qwen queue',a['state'],a['phase'],'heartbeat age',round(time.time()-a['heartbeat_unix']),'s')
    if (P/'family/state.json').exists():print('Family queue',read(P/'family/state.json'))
    w=tail(P/'witness.jsonl')
    print('Witness age',round(time.time()-w['at'],1),'s')
    for c in w['cards']:
        print('GPU',c['i'],str(c['u'])+'%',c['job'] or 'holder')
    audits=[read(f) for f in P.glob('*-1/audit.json')]
    print('Verified individual receipts',sum(a['receipts'] for a in audits if a['verified']))
    if (P/'budget.jsonl').exists():
        rows=[json.loads(s)for s in (P/'budget.jsonl').read_text().splitlines()]
        print('Qwen queue GPU hours settled',round(sum(x.get('actual',0)for x in rows),3))
    for f in sorted(P.glob('*-1/launch.json')):
        if (f.parent/'audit.json').exists():continue
        for job,t in read(f)['tasks'].items():
            print(job,end=' ')
            for name,key in [('exposures','n'),('outputs','r')]:
                p=f.parent/job/name
                if t[key]:
                    n=sum(1 for _ in p.open('rb')) if p.exists() else 0
                    print(name,n,'/',t[key],end=' ')
            print()
if __name__=='__main__':progress()

"""Read-only status of the original and parallel AndroidWorld development pilots."""
import json,time,datetime,collections
from pathlib import Path
from training_status import show
P=Path(__file__).resolve().parent/'private'
def read(f):return json.loads(f.read_bytes())
def stamp(t):return datetime.datetime.fromtimestamp(t,datetime.timezone.utc).isoformat(timespec='seconds')
def recent(path):
    if path.exists():
        for line in reversed(path.read_text(errors='replace').splitlines()):
            if line.startswith('{"utc":'):
                print(path.relative_to(P),line[:205])
                break
def progress():
    st=read(P/'status.json')
    print('Queue',st['phase'],stamp(st['at']),'age',round(time.time()-st['at']),'s')
    show()
    dual=(P/'dual.log').exists()
    code=P/('dual.exit' if dual else 'repair.exit' if (P/'repair.log').exists() else 'queue.exit')
    if code.exists():print('Queue exit code',code.read_text().strip())
    if dual:
        print('GPU 2 and 3 are planned targets. Emulator startup and reset checks are CPU-only.')
        for i in [2,3]:
            d=P/'dual5102'/f'gpu{i}'
            recent(d/'private/check.log')
            if (d/'preflight.exit').exists():print('GPU',i,'preflight exit',(d/'preflight.exit').read_text().strip())
            recent(P/f'gpu{i}.log')
            if (d/'receipt.json').exists():print('GPU',i,'holder verified')
    else:
        logs=[p for p in [P/'preflight.log',*P.glob('check-*.log'),P/'gpu3.log',P/'cpu.log'] if p.exists()]
        if logs:recent(max(logs,key=lambda p:p.stat().st_mtime))
    for seed in [5101,5102]:
        runs=[P/f'live-{seed}']
        if seed==5102 and dual and not (runs[0]/'summary.json').is_file():
            runs=[P/'dual5102'/f'gpu{i}'/'private/live-5102' for i in [2,3]]
        results=[r for run in runs if (run/'episodes.json').exists() for r in read(run/'episodes.json')]
        steps=sum(1 for run in runs for p in run.glob('*/*.output.json'))
        print('Seed',seed,'completed',len(results),'/ 16','scored',sum(r['reward'] is not None for r in results),
              'successes',sum(r['reward']==1 for r in results),'decodes',steps)
        if not results:continue
        print('Reasons',dict(collections.Counter(r['reason'] for r in results)))
        groups=collections.defaultdict(list)
        for r in results:groups[r['task'],r['arm']].append(r)
        for (task,arm),group in groups.items():
            print(task,arm,{r['cell']:r['reward'] for r in group})
    print('Development only. Null rewards indicate infrastructure failures.')
if __name__=='__main__':progress()

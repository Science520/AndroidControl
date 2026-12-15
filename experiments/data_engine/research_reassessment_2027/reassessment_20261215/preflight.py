"""Read-only. Fail closed if the v5 profile, holder or registry is inconsistent."""
import sys,json,os
from pathlib import Path
d=Path(__file__).resolve().parent
v=d.parents[3]/'experiments/gui_factory/resource_manager/v5_selective'
sys.path.insert(0,str(v))
import selective as engine
if os.getenv('SELECTIVE_FAKE_DIR'):raise RuntimeError('simulation environment')
b=engine.Live()
reg=json.loads((v.parent/'v3/private/holder.json').read_text())
print('registered',[(x['index'],x['uuid']) for x in reg['gpus']])
snap=b.snapshot()
print('live',snap)
for x in snap['gpu_processes']:
 p=Path('/proc')/str(x['pid'])
 print('CUDA pid',x['pid'],'proc uid if visible',p.stat().st_uid if p.exists() else None)
ledger=json.loads((v/'private/allocations.json').read_text())
print('active leases',len(ledger))
if ledger:raise RuntimeError('active lease')
profile=b.profile()
found=engine.h3.matching(profile)
if len(found)!=1:raise RuntimeError('holder not unique')
check=engine.inspect(b,profile,found[0],tolerate_foreign=True)
print('inspection',check)
if not check['ok'] or not any(not w.get('foreign_cuda_pids') for w in check['workers']):raise RuntimeError('no safe allocation')

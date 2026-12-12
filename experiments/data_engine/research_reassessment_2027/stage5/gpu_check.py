from pathlib import Path
import sys,json,os
p=Path(__file__).resolve().parents[3]/'gui_factory/resource_manager/v5_selective'
sys.path.insert(0,str(p))
import selective as v
b=v.Live()
print(b.snapshot(),flush=True)
print('v5 allocations',json.load((p/'private/allocations.json').open()),flush=True)
profile=b.profile()
hb=v.heartbeat(profile)
print(v.inspect(b,profile,v.v3.identity(hb['pid']) if hb else None))

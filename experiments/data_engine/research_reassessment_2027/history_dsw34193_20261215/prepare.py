"""Build a new private node profile without rewriting the old allocation or frozen inputs."""
from pathlib import Path
import sys,shutil,hashlib,json,os
n=Path(__file__).resolve().parent
root=n.parents[3]
j=n/'private'
s=j/'site'
r=n.parent
h=r/'history_resume_20261215'
d=r/'reassessment_20261215'
f=root/'experiments/gui_factory'
v=f/'resource_manager/v5_selective'
b=v.parent/'v3'
sf=s/'experiments/gui_factory'
sv=sf/'resource_manager/v5_selective'
sb=sv.parent/'v3'
sd=s/d.relative_to(root)
for p in (sv,sb/'private',sd,s/'scripts',s/'reports/spatial_translation'):
    p.mkdir(parents=True,exist_ok=False,mode=0o700)
for a,t in [(v/'selective.py',sv),(v/'job_exec.py',sv),(b/'lease.py',sb),(b/'holders.py',sb),(d/'preflight.py',sd)]:
    shutil.copyfile(a,t/a.name)
    assert a.read_bytes()==(t/a.name).read_bytes()
for a,t in [(v/'private',sv/'private'),(b/'private/holder.lock',sb/'private/holder.lock'),(f/'queue',sf/'queue')]:
    assert a.exists()
    t.symlink_to(a)
    assert a.samefile(t)
p=json.loads((b/'private/holder.json').read_text())
src=Path(p['script']).read_bytes()
assert hashlib.sha256(src).hexdigest()==p['script_sha256']
txt=src.decode()
def change(before,after):
    global txt
    assert txt.count(before)==1
    txt=txt.replace(before,after)
# Use the original computation and duty controller. Stagger startup, verify live UUIDs
# and require the previous occupier to relinquish that GPU before touching the next.
change('    ctx = mp.get_context', '''    expected = json.loads((ROOT.parent/'current.json').read_text())
    assert [nv.nvmlDeviceGetUUID(nv.nvmlDeviceGetHandleByIndex(i)) for i in range(nv.nvmlDeviceGetCount())] == [g['uuid'] for g in expected['gpus']]
    ctx = mp.get_context''')
change('            duty = ctx.Value', '''            old = [x['pid'] for x in expected['gpu_processes'] if x['gpu_uuid']==expected['gpus'][index]['uuid']]
            while True:
                present = [p.pid for p in nv.nvmlDeviceGetComputeRunningProcesses(handle)]
                if present in (old, []): break
                print(time.time(), 'unrecognized CUDA context, waiting', index, flush=True)
                time.sleep(5)
            print(time.time(), 'begin transition', index, flush=True)
            duty = ctx.Value''')
change('        while not requested[0]:','''            good = 0
            polls = 0
            while good < 3 and not requested[0]:
                time.sleep(1)
                polls += 1
                other = nv.nvmlDeviceGetComputeRunningProcesses(handle)
                util = nv.nvmlDeviceGetUtilizationRates(handle).gpu
                healthy = (proc.is_alive() and len(other)==1 and other[0].pid not in old and util>0)
                good = good+1 if healthy else 0
                if polls%10==0: print(time.time(), 'transition check',index,polls,util,len(other),proc.is_alive(),flush=True)
            print(time.time(), 'handover verified', index, proc.pid, flush=True)
        while not requested[0]:''')
# Keep routine heartbeat on disk, avoid unbounded stdout.
change('            print(json.dumps(status), flush=True)','            if int(status["at"]) % 600 < 5: print("heartbeat", status["at"], flush=True)')
(s/'scripts/gpu_utilization_supplement.py').write_text(txt)
# The node launcher changes only the two resource paths plus new checks.
q=(h/'launch.sh').read_text()
for var,dest in [('V',v),('D',d)]:
    a=f'{var}={dest.relative_to(root)}\n'
    assert q.count(a)==1
    q=q.replace(a,f'{var}={s.relative_to(root)/dest.relative_to(root)}\n')
check='sha256sum --quiet -c "$H/manager.sha256"\n'
q=q.replace(check,check+'sha256sum --quiet -c "'+str(n.relative_to(root)/'node.sha256')+'"\n')
(n/'launch.sh').write_text(q)
pins=[sv/'selective.py',sv/'job_exec.py',sb/'holders.py',sb/'lease.py',sd/'preflight.py',s/'scripts/gpu_utilization_supplement.py',n/'launch.sh',n/'prepare.py',j/'current.json',b/'private/holder.json']
with (n/'node.sha256').open('x') as g:
    for a in pins:
        print(hashlib.sha256(a.read_bytes()).hexdigest(),str(a.relative_to(root)),sep='  ',file=g)
print('Copied five byte-identical manager modules. Shared queue, allocation ledger and holder lock verified.')

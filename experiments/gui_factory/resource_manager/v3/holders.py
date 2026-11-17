"""Exact ECHO service adapter. No generic training-job preemption."""
import contextlib, fcntl, hashlib, json, os, pathlib, signal, subprocess, time
import lease
BASE=pathlib.Path(__file__).resolve().parent
REGISTRY=BASE/'private/holder.json'
def digest(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def load():
 p=json.loads(REGISTRY.read_text())
 if digest(p['script'])!=p['script_sha256']: raise RuntimeError('original holder code changed')
 expected=p['gpus']; actual=lease.gpu_state()['gpus']
 if [(g['index'],g['uuid']) for g in actual]!=[(g['index'],g['uuid']) for g in expected]: raise RuntimeError('device order changed; original numeric-index holder unsafe')
 return p
@contextlib.contextmanager
def locked():
 with (BASE/'private/holder.lock').open('a') as f:
  fcntl.flock(f,fcntl.LOCK_EX); yield

def matching(p):
 found=[]
 for proc in pathlib.Path('/proc').glob('[0-9]*'):
  try:
   argv=[b.decode() for b in (proc/'cmdline').read_bytes().split(b'\0') if b]
   if argv==p['argv']:
    ident=lease.identity(int(proc.name))
    if ident: found.append(ident)
  except (OSError,UnicodeError): pass
 if len(found)>1: raise RuntimeError('duplicate original holder parents; no automatic changes')
 return found

def inspect(p,ident):
 if not lease.alive(ident): raise RuntimeError('holder parent absent or PID reused')
 proc=pathlib.Path('/proc')/str(ident['pid'])
 env=dict(b.decode().split('=',1) for b in (proc/'environ').read_bytes().split(b'\0') if b'=' in b)
 if str((proc/'cwd').resolve())!=p['cwd'] or env!=p['env']: raise RuntimeError('holder cwd/environment differs from original')
 if proc.stat().st_uid!=p['uid']: raise RuntimeError('holder UID differs')
 status=json.loads(pathlib.Path(p['status_path']).read_text())
 if status['pid']!=ident['pid'] or time.time()-status['at']>20: raise RuntimeError('holder heartbeat stale')
 if len(status['gpus'])!=len(p['gpus']): raise RuntimeError('holder worker count differs')
 gpu=lease.gpu_state(); children=[]
 for row in status['gpus']:
  child=lease.identity(row['worker_pid'])
  if not child: raise RuntimeError('holder worker missing')
  cp=pathlib.Path('/proc')/str(child['pid'])
  stat=(cp/'stat').read_text(); fields=stat[stat.rfind(')')+2:].split()
  if int(fields[1])!=ident['pid'] or fields[0] in ('T','t'): raise RuntimeError('holder worker not supervised/running')
  ce=dict(b.decode().split('=',1) for b in (cp/'environ').read_bytes().split(b'\0') if b'=' in b)
  # /proc/environ need not reflect Python's post-spawn CUDA mask; source and heartbeat establish index mapping.
  g=next(g for g in gpu['gpus'] if g['index']==row['gpu'])
  if not 400<=g['memory_mib']<=800: raise RuntimeError('unexpected per-device memory; inspect possible foreign workload')
  if len([x for x in gpu['gpu_processes'] if x['gpu_uuid']==g['uuid']])!=1: raise RuntimeError('unexpected CUDA context count; foreign workload possible')
  if g['utilization']<1: raise RuntimeError('holder computation not observed')
  children.append(dict(identity=child,gpu=row['gpu'],gpu_uuid=g['uuid'],memory_mib=g['memory_mib'],utilization=g['utilization']))
 return dict(parent=ident,workers=children,heartbeat=status,environment_matches=True,cwd_matches=True,code_sha256=p['script_sha256'])

def restore(p,d):
 """Idempotent by argv + env + cwd + PID/start/boot, serialized with singleton service."""
 d=pathlib.Path(d)
 with locked():
  if digest(p['script'])!=p['script_sha256']: raise RuntimeError('holder code mismatch')
  # Revalidate device identities before replaying numeric-index configuration.
  load()
  matches=matching(p)
  if matches: ident=matches[0]
  else:
   state=lease.gpu_state()
   if not all(lease.eligible(state,g['uuid']) for g in p['gpus']): raise RuntimeError('GPU occupied; no holder launched over foreign workload')
   with (d/'holder.log').open('ab') as log:
    proc=subprocess.Popen(p['argv'],env=p['env'],cwd=p['cwd'],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
   ident=lease.identity(proc.pid)
   lease.write(d/('holder-launch-'+str(time.time_ns())+'.json'),dict(at=lease.now(),identity=ident),True)
  error=None
  for _ in range(30):
   try:
    result=inspect(p,ident); time.sleep(6); result2=inspect(p,ident)
    if result['parent']!=result2['parent']: raise RuntimeError('parent changed')
    lease.write(d/('holder-verification-'+str(time.time_ns())+'.json'),result2,True)
    return result2
   except (OSError,ValueError,RuntimeError,KeyError) as e: error=e;time.sleep(2)
  raise RuntimeError('holder not verified: '+str(error))

def capture(d):
 p=load(); matches=matching(p)
 if not matches: return []
 inspect(p,matches[0])
 proc=pathlib.Path('/proc')/str(matches[0]['pid'])
 p['captured_identity']=matches[0]
 p['captured_process_detail']=lease.detail(matches[0]['pid'])
 p['captured_children']=[lease.identity(int(x)) for x in (proc/'task'/str(matches[0]['pid'])/'children').read_text().split()]
 p['captured_at']=lease.now()
 lease.write(pathlib.Path(d)/'holder-original.json',p,True)
 return [dict(profile='holder-original.json',sha256=digest(pathlib.Path(d)/'holder-original.json'),identity=matches[0])]

def suspend(d,record):
 d=pathlib.Path(d); p=json.loads((d/record['profile']).read_text())
 if digest(d/record['profile'])!=record['sha256']: raise RuntimeError('holder profile mutated')
 with locked():
  ident=record['identity']
  if not lease.alive(ident): raise RuntimeError('original holder identity changed before suspension')
  inspect(p,ident)
  # Durable intent precedes the signal; recovery restores even if the owner crashes immediately afterward.
  lease.write(d/'holder-suspension-intent.json',dict(at=lease.now(),original=ident,signal='SIGTERM'),True)
  os.kill(ident['pid'],signal.SIGTERM)
  for _ in range(90):
   if not lease.alive(ident) and not any(lease.alive(c) for c in p['captured_children'] if c): break
   time.sleep(1)
  else: raise RuntimeError('original holder process tree did not exit')
  lease.write(d/'holder-suspended.json',dict(at=lease.now(),original=ident),True)

def restore_suspended(d,m):
 results=[]
 if not (pathlib.Path(d)/'holder-suspension-intent.json').exists(): return results
 for r in m['original_workloads']:
  path=pathlib.Path(d)/r['profile']
  if digest(path)!=r['sha256']: raise RuntimeError('holder profile hash changed')
  results.append(restore(json.loads(path.read_text()),d))
 return results

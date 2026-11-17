"""Auditable GPU leases. This version supports idle allocations only.
Busy allocations fail closed: no generic signal can safely checkpoint an arbitrary
training controller. Add and test a workload-specific adapter before preemption.
"""
import argparse,csv,datetime,fcntl,hashlib,json,os,pathlib,signal,subprocess,sys,time,uuid
BASE=pathlib.Path(__file__).resolve().parent
FACTORY=BASE.parents[1]

def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def write(p,d,immutable=False):
 p=pathlib.Path(p);p.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
 flags=os.O_WRONLY|os.O_CREAT|(os.O_EXCL if immutable else os.O_TRUNC)
 fd=os.open(p,flags,0o600)
 with os.fdopen(fd,'w') as f:json.dump(d,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 if immutable:p.chmod(0o400)
def cmd(a):return subprocess.check_output(a,text=True,timeout=30).strip()
def identity(pid):
 try:
  p=pathlib.Path('/proc')/str(pid);s=(p/'stat').read_text();fields=s[s.rfind(')')+2:].split()
  if fields[0]=='Z':return None
  return {'pid':int(pid),'start_ticks':int(fields[19]),'boot_id':pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip()}
 except (OSError,ValueError):return None
def alive(i):return bool(i) and identity(i['pid'])==i
def detail(pid):
 i=identity(pid)
 if not i:return {'pid':pid,'inspection':'not visible in PID namespace'}
 p=pathlib.Path('/proc')/str(pid);d=dict(i)
 for key,fn in [('command',lambda:(p/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace')),('cwd',lambda:os.readlink(p/'cwd')),('uid',lambda:p.stat().st_uid),('status',lambda:(p/'status').read_text()),('environment_private',lambda:(p/'environ').read_bytes().decode(errors='replace').split('\0'))]:
  try:d[key]=fn()
  except OSError:d[key]='unreadable'
 d.update(checkpoint_location='not independently established',progress='not independently established',supervisor='requires workload-specific verification',launch_configuration='observed command/environment only; not proven restart recipe')
 return d
def gpu_state():
 g=list(csv.reader(cmd(['nvidia-smi','--query-gpu=index,uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits']).splitlines()))
 raw=cmd(['nvidia-smi','--query-compute-apps=gpu_uuid,pid,used_gpu_memory','--format=csv,noheader,nounits'])
 procs=[{'gpu_uuid':r[0].strip(),'pid':int(r[1]),'memory_mib':r[2].strip()} for r in csv.reader(raw.splitlines()) if len(r)==3]
 return {'at':now(),'gpus':[dict(index=int(r[0]),uuid=r[1].strip(),memory_mib=int(r[2]),utilization=int(r[3])) for r in g],'gpu_processes':procs}
def capture(out):
 s=gpu_state();s['process_details']=[detail(p['pid']) for p in s['gpu_processes']]
 try:s['tmux_panes']=cmd(['tmux','list-panes','-a','-F','#{session_name}:#{window_name} pid=#{pane_pid} command=#{pane_current_command} cwd=#{pane_current_path}'])
 except subprocess.CalledProcessError:s['tmux_panes']='unavailable'
 s['policy']='No holder restoration. Busy workloads require separately verified checkpoint/controller adapters.'
 write(out,s,True);return s
def eligible(state,gpu):
 g=next((g for g in state['gpus'] if g['uuid']==gpu),None)
 return bool(g and g['memory_mib']<=64 and g['utilization']==0 and not any(p['gpu_uuid']==gpu for p in state['gpu_processes']))
def verified_manifest(directory):
 d=pathlib.Path(directory);b=(d/'lease.json').read_bytes();assert hashlib.sha256(b).hexdigest()==(d/'lease.sha256').read_text().strip(),'lease manifest mutated';return d,json.loads(b)
def _restore(directory):
 d,m=verified_manifest(directory)
 if (d/'restoration_report.json').exists() and json.loads((d/'restoration_report.json').read_text()).get('verified'):return json.loads((d/'restoration_report.json').read_text())
 if alive(m['owner']):raise RuntimeError('lease owner still alive; refusing competing restoration')
 child=json.loads((d/'child.json').read_text()) if (d/'child.json').exists() else None
 if child and alive(child):
  os.kill(child['pid'],signal.SIGTERM)
  for _ in range(30):
   if not alive(child):break
   time.sleep(1)
  if alive(child):raise RuntimeError('own child did not exit gracefully; manual inspection required')
 if m['original_workloads']:raise RuntimeError('no approved restoration adapter for original workloads')
 return verify(directory)
def restore(directory):
 d=pathlib.Path(directory)
 with (d/'restoration.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  return _restore(directory)
def verify(directory):
 d,m=verified_manifest(directory);observations=[];stable=0
 for _ in range(16):
  state=gpu_state();observations.append(state)
  stable=stable+1 if eligible(state,m['gpu_uuid']) else 0
  if stable>=2:break
  time.sleep(2)
 ok=stable>=2
 report={'at':now(),'verified':ok,'observations':observations,'state':state,'original_workloads':m['original_workloads'],'restored_count':0,'reason':'idle original allocation; no original workload displaced; two consecutive idle samples','duplicate_original_processes':False if not m['original_workloads'] else None}
 write(d/('verification-'+uuid.uuid4().hex+'.json'),report,True)
 if not ok:raise RuntimeError('GPU failed consecutive idle checks; no unknown process killed')
 if not (d/'restoration_report.json').exists():write(d/'restoration_report.json',report,True)
 return report
def watchdog(directory):
 d,m=verified_manifest(directory)
 while alive(m['owner']) and not (d/'released.json').exists():time.sleep(5)
 if (d/'released.json').exists():return
 try:restore(d);write(d/'recovered.json',{'at':now(),'reason':'owner exited without release'})
 except Exception as e:write(d/'recovery_failed.json',{'at':now(),'error':str(e)});raise

def run(args):
 d=pathlib.Path(args.directory).resolve();d.mkdir(parents=True,exist_ok=False,mode=0o700)
 # Same global lock used by existing GPU workers. Never launch two factory GPU jobs concurrently.
 with (FACTORY/'queue/factory_gpu.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  state=capture(d/'original_state.json')
  candidates=[g['uuid'] for g in state['gpus'] if (not args.gpu or args.gpu==g['uuid']) and eligible(state,g['uuid'])]
  if not candidates:raise RuntimeError('no idle GPU; checkpointed preemption adapter required')
  gpu=candidates[0]
  with (FACTORY/'queue'/f'{gpu}.lock').open('a') as glock:
   fcntl.flock(glock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   assert eligible(gpu_state(),gpu),'GPU became busy before lease'
   m={'version':2,'at':now(),'controller_sha256':hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),'lease_id':uuid.uuid4().hex,'gpu_uuid':gpu,'owner':identity(os.getpid()),'original_workloads':[],'original_state_sha256':hashlib.sha256((d/'original_state.json').read_bytes()).hexdigest(),'argv':args.command,'resource_estimate':{'peak_memory_gib':args.memory_gib,'runtime_seconds':args.timeout},'mode':'idle_only_fail_closed_on_busy'}
   write(d/'lease.json',m,True);(d/'lease.sha256').write_text(hashlib.sha256((d/'lease.json').read_bytes()).hexdigest()+'\n');(d/'lease.sha256').chmod(0o400)
   watchdog_log=(d/'watchdog.log').open('a');w=subprocess.Popen([sys.executable,str(BASE/'lease.py'),'watchdog',str(d)],start_new_session=True,stdout=watchdog_log,stderr=subprocess.STDOUT)
   env=os.environ.copy();env['CUDA_VISIBLE_DEVICES']=gpu;env['GUI_GPU_LEASE']=str(d)
   p=None;code=1
   def stop(*_):
    if p and p.poll() is None:p.terminate()
    raise KeyboardInterrupt()
   signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
   try:
    with (d/'job.log').open('w') as log:
     p=subprocess.Popen([sys.executable,str(BASE/'registered_exec.py'),str(d),*args.command],env=env,stdout=log,stderr=subprocess.STDOUT);write(d/'child.json',identity(p.pid),True)
     code=p.wait(timeout=args.timeout)
   finally:
    if p and p.poll() is None:
     p.terminate()
     try:p.wait(timeout=60)
     except subprocess.TimeoutExpired:raise RuntimeError('own workload still alive; watchdog retains responsibility')
    for _ in range(15):
     if eligible(gpu_state(),gpu):break
     time.sleep(2)
    verify(d);(d/'restoration_report.json').chmod(0o400);write(d/'released.json',{'at':now(),'exit_code':code,'restoration_verified':True},True)
   return code

def main():
 p=argparse.ArgumentParser();s=p.add_subparsers(dest='mode',required=True)
 for mode in ('capture','restore','verify','watchdog'):
  z=s.add_parser(mode);z.add_argument('directory')
 z=s.add_parser('run');z.add_argument('--directory',required=True);z.add_argument('--gpu');z.add_argument('--memory-gib',type=float,required=True);z.add_argument('--timeout',type=int,required=True);z.add_argument('command',nargs=argparse.REMAINDER)
 a=p.parse_args()
 if a.mode=='run':a.command=a.command[1:] if a.command[:1]==['--'] else a.command;sys.exit(run(a))
 if a.mode=='capture':capture(pathlib.Path(a.directory)/'original_state.json')
 else:{'restore':restore,'verify':verify,'watchdog':watchdog}[a.mode](a.directory)
if __name__=='__main__':main()

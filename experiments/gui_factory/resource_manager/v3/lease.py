"""Version 3: exact original-holder restoration is mandatory; genuine jobs fail closed."""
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
 s['policy']='Restore exactly suspended registered holders; genuine jobs require verified workload-specific adapters.'
 write(out,s,True);return s
def eligible(state,gpu):
 g=next((g for g in state['gpus'] if g['uuid']==gpu),None)
 return bool(g and g['memory_mib']<=64 and g['utilization']==0 and not any(p['gpu_uuid']==gpu for p in state['gpu_processes']))
def verified_manifest(directory):
 d=pathlib.Path(directory);b=(d/'lease.json').read_bytes();assert hashlib.sha256(b).hexdigest()==(d/'lease.sha256').read_text().strip(),'lease manifest mutated';return d,json.loads(b)
def _restore(directory,owner_releasing=False):
 import holders
 d,m=verified_manifest(directory)
 if (d/'restoration_report.json').exists():
  r=json.loads((d/'restoration_report.json').read_text())
  if r.get('verified'):return r
 if alive(m['owner']) and not owner_releasing:raise RuntimeError('lease owner still alive')
 child=json.loads((d/'child.json').read_text()) if (d/'child.json').exists() else None
 if child and alive(child):
  os.kill(child['pid'],signal.SIGTERM)
  for _ in range(60):
   if not alive(child):break
   time.sleep(1)
  if alive(child):raise RuntimeError('own child still alive; no foreign processes signalled')
 # Never start a holder over unreleased CUDA contexts or an intervening workload.
 # A crash after a holder was restarted is handled by exact service inspection.
 records=m['original_workloads'];already_running=False
 if records:
  profile=json.loads((d/records[0]['profile']).read_text())
  found=holders.matching(profile)
  if found:
   holders.inspect(profile,found[0]);already_running=True
 if not already_running:
  stable=0
  for _ in range(30):
   state=gpu_state()
   required=m['affected_gpu_uuids']
   stable=stable+1 if all(eligible(state,g) for g in required) else 0
   if stable>=2:break
   time.sleep(2)
  if stable<2:raise RuntimeError('CUDA release unverified; no foreign workload killed')
 if not (d/'gpu_lease_released.json').exists():write(d/'gpu_lease_released.json',{'at':now(),'gpu_lease_released':True,'child_exited':not alive(child),'holder_already_running':already_running},True)
 restored=holders.restore_suspended(d,m)
 r={'at':now(),'verified':True,'gpu_lease_released':True,'original_holders_restored':True,'holders':restored,'genuine_training_jobs_restored':'not_applicable_none_suspended','suspended_holder_count':len(restored),'restoration_policy':'exact recorded holders; no generic genuine-training preemption'}
 write(d/'restoration_report.json',r,True)
 return r

def restore(directory,owner_releasing=False):
 d=pathlib.Path(directory)
 with (d/'restoration.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  return _restore(d,owner_releasing)

def verify(directory):
 import holders
 d,m=verified_manifest(directory)
 if not (d/'restoration_report.json').exists():raise RuntimeError('restoration incomplete')
 r=json.loads((d/'restoration_report.json').read_text())
 for record in m['original_workloads']:
  if not (d/'holder-suspension-intent.json').exists():continue
  p=json.loads((d/record['profile']).read_text());found=holders.matching(p)
  if not found:raise RuntimeError('restored original holder no longer running')
  holders.inspect(p,found[0])
 if not r['gpu_lease_released'] or not r['original_holders_restored']:raise RuntimeError('incomplete states')
 write(d/('verification-'+uuid.uuid4().hex+'.json'),{'at':now(),'verified':True,'states':r},True)
 return r

def watchdog(directory):
 d,m=verified_manifest(directory)
 while alive(m['owner']):time.sleep(5)
 while True:
  try:
   with (FACTORY/'queue/factory_gpu.lock').open('a') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    restore(d)
   print(now(),'restoration complete',flush=True);return
  except Exception as e:
   write(d/('recovery-failure-'+uuid.uuid4().hex+'.json'),{'at':now(),'error':str(e)},True)
   print(now(),'restoration pending:',str(e),flush=True);time.sleep(30)

def run(args):
 import holders
 d=pathlib.Path(args.directory).resolve();d.mkdir(parents=True,exist_ok=False,mode=0o700)
 with (FACTORY/'queue/factory_gpu.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  active=BASE/'private/active.json'
  if active.exists():
   previous=json.loads(active.read_text())['directory'];restore(previous)
  state=capture(d/'original_state.json')
  records=holders.capture(d)
  affected=[g['uuid'] for g in state['gpus']] if records else []
  candidates=[g['uuid'] for g in state['gpus'] if not args.gpu or args.gpu==g['uuid']]
  if not records:candidates=[g for g in candidates if eligible(state,g)]
  if not candidates:raise RuntimeError('no available GPU; genuine workload adapter required')
  gpu=candidates[0]
  if not affected:affected=[gpu]
  m={'version':3,'at':now(),'controller_sha256':hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),'adapter_sha256':hashlib.sha256((BASE/'holders.py').read_bytes()).hexdigest(),'lease_id':uuid.uuid4().hex,'gpu_uuid':gpu,'affected_gpu_uuids':affected,'owner':identity(os.getpid()),'original_workloads':records,'original_state_sha256':hashlib.sha256((d/'original_state.json').read_bytes()).hexdigest(),'argv':args.command,'resource_estimate':{'peak_memory_gib':args.memory_gib,'runtime_seconds':args.timeout},'mode':'exact_holder_restore_or_idle; genuine_preemption_unsupported'}
  write(d/'lease.json',m,True);(d/'lease.sha256').write_text(hashlib.sha256((d/'lease.json').read_bytes()).hexdigest()+'\n');(d/'lease.sha256').chmod(0o400)
  write(active,{'directory':str(d)})
  with (d/'watchdog.log').open('a') as log:
   w=subprocess.Popen([sys.executable,str(BASE/'lease.py'),'watchdog',str(d)],start_new_session=True,stdout=log,stderr=subprocess.STDOUT)
  write(d/'watchdog.json',identity(w.pid),True)
  p=None;code=1
  def stop(*_):
   if p and p.poll() is None:p.terminate()
   raise KeyboardInterrupt()
  signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
  try:
   for r in records:holders.suspend(d,r)
   for _ in range(30):
    if all(eligible(gpu_state(),g) for g in affected):break
    time.sleep(2)
   else:raise RuntimeError('GPU release failed; experiment not launched')
   env=os.environ.copy();env['CUDA_VISIBLE_DEVICES']=gpu;env['GUI_GPU_LEASE']=str(d)
   with (d/'job.log').open('w') as log:
    p=subprocess.Popen([sys.executable,str(BASE/'registered_exec.py'),str(d),*args.command],env=env,stdout=log,stderr=subprocess.STDOUT)
    write(d/'child.json',identity(p.pid),True);code=p.wait(timeout=args.timeout)
  finally:
   if p and p.poll() is None:
    p.terminate();p.wait(timeout=60)
   restore(d,owner_releasing=True)
   write(d/'released.json',{'at':now(),'exit_code':code,'gpu_lease_released':True,'original_holders_restored':True,'genuine_training_jobs_restored':'not_applicable_none_suspended'},True)
  return code

def main():
 p=argparse.ArgumentParser();s=p.add_subparsers(dest='mode',required=True)
 for mode in ('capture','restore','verify','watchdog'):
  z=s.add_parser(mode);z.add_argument('directory')
 z=s.add_parser('run');z.add_argument('--directory',required=True);z.add_argument('--gpu');z.add_argument('--memory-gib',type=float,required=True);z.add_argument('--timeout',type=int,required=True);z.add_argument('command',nargs=argparse.REMAINDER)
 a=p.parse_args()
 if a.mode=='run':
  a.command=a.command[1:] if a.command[:1]==['--'] else a.command
  if not a.command:p.error('command required')
  sys.exit(run(a))
 if a.mode=='capture':capture(pathlib.Path(a.directory)/'original_state.json')
 else:{'restore':restore,'verify':verify,'watchdog':watchdog}[a.mode](a.directory)
if __name__=='__main__':main()

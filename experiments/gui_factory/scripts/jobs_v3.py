"""Versioned queue: all declared GPU jobs use resource-manager v3."""
import sys
import argparse,fcntl,json,os,signal,sqlite3,subprocess,time
from common import *
DB=BASE/'queue/jobs.sqlite3'
def connect():
 c=sqlite3.connect(DB,timeout=30);c.row_factory=sqlite3.Row;c.execute('pragma journal_mode=WAL');c.execute('create table if not exists jobs(id text primary key, class text, spec text, state text, attempt integer default 0, worker_pid integer, child_pid integer, updated text, error text)');c.commit();return c
def status(c):
 rows=[dict(r) for r in c.execute('select id,class,state,attempt,worker_pid,child_pid,updated,error from jobs order by id')];save(BASE/'job_status.json',{'updated_at':now(),'jobs':rows,'resource_policy':'GPU jobs require v3 leases and exact original-holder restoration; genuine preemption unsupported','persistent_queue':str(DB)})
def submit(spec):
 c=connect();s=json.dumps(spec,sort_keys=True);old=c.execute('select spec from jobs where id=?',(spec['id'],)).fetchone()
 if old:
  if old['spec']!=s:raise ValueError('existing job ID has different spec; version the job')
 else:c.execute('insert into jobs(id,class,spec,state,updated) values(?,?,?,?,?)',(spec['id'],spec['class'],s,'pending',now()));c.commit()
 status(c)
def free_gpu():
 global_lock=(BASE/'queue/factory_gpu.lock').open('a')
 try:fcntl.flock(global_lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 except BlockingIOError:global_lock.close();return None
 p=subprocess.run(['nvidia-smi','--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=15)
 if p.returncode:global_lock.close();return None
 alloc=json.loads((BASE/'registry/allocation.json').read_text())['allowed_gpu_uuids']
 for line in p.stdout.splitlines():
  uuid,mem,util=[x.strip() for x in line.split(',')]
  if uuid not in alloc or int(mem)>256 or int(util)>10:continue
  f=(BASE/'queue'/f'{uuid}.lock').open('a')
  try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);return uuid,(f,global_lock)
  except BlockingIOError:f.close()
 global_lock.close();return None
stop=False
def shutdown(*_):
 global stop;stop=True

def worker(kind):
 signal.signal(signal.SIGTERM,shutdown);signal.signal(signal.SIGINT,shutdown);c=connect();log('Worker ready '+kind)
 while not stop:
  ready=None
  for row in c.execute('select * from jobs where class=? and state in ("pending","waiting_resource") order by id',(kind,)).fetchall():
   spec=json.loads(row['spec']);deps=spec.get('dependencies',[])
   if any(not (r:=c.execute('select state from jobs where id=?',(d,)).fetchone()) or r['state']!='succeeded' for d in deps):continue
   ready=(row,spec);break
  if ready is None:status(c);time.sleep(10);continue
  row,spec=ready;gpu=None
  c.execute('begin immediate');cur=c.execute('update jobs set state="running",attempt=attempt+1,worker_pid=?,updated=? where id=? and state in ("pending","waiting_resource")',(os.getpid(),now(),row['id']));c.commit()
  if cur.rowcount!=1:
   if gpu:
    for handle in gpu[1]:handle.close()
   continue
  env=os.environ.copy();env.update({'CUDA_VISIBLE_DEVICES':gpu[0] if gpu else '', 'PYTHONDONTWRITEBYTECODE':'1','OMP_NUM_THREADS':'4','MKL_NUM_THREADS':'4','HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','PYTHONPATH':str(ROOT/'src')})
  logpath=BASE/'logs'/f'{row["id"]}.attempt{row["attempt"]+1}.log';error=None;ok=False
  try:
   command=spec['argv'];outer_timeout=spec.get('timeout_seconds',1800)
   if spec.get('gpu'):
    if not isinstance(spec.get('memory_gib'),(int,float)) or spec['memory_gib']<=0:raise ValueError('GPU job requires positive memory_gib estimate')
    lease_dir=BASE/'leases'/(row['id']+'.attempt'+str(row['attempt']+1))
    command=[sys.executable,str(BASE/'resource_manager/acquire_gpu_lease.py'),'--directory',str(lease_dir),'--memory-gib',str(spec['memory_gib']),'--timeout',str(outer_timeout),'--',*command]
    outer_timeout+=300
   elif any('resource_manager/v2/' in str(x) for x in command):
    raise ValueError('historical v2 controller forbidden for new jobs; use current lease wrapper')
   with logpath.open('w') as f:
    f.write(json.dumps({'at':now(),'job':spec,'gpu_uuid':gpu[0] if gpu else None})+'\n');f.flush();p=subprocess.Popen(command,cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT);c.execute('update jobs set child_pid=? where id=?',(p.pid,row['id']));c.commit();status(c)
    try:code=p.wait(timeout=outer_timeout)
    except subprocess.TimeoutExpired:
     # Only this worker's own child; never other jobs.
     p.terminate()
     try:p.wait(timeout=30)
     except subprocess.TimeoutExpired:p.kill();p.wait()
     raise RuntimeError('job runtime budget exceeded; own child stopped')
   if code:raise RuntimeError(f'exit{code}; see {logpath}')
   artifact=ROOT/spec['artifact'];m=json.loads(artifact.read_text())
   for item in m['files']:
    if sha(artifact.parent/item['path'])!=item['sha256']:raise ValueError('artifact checksum mismatch')
   ok=True
  except Exception as exc:error=str(exc);log(error)
  finally:
   if gpu:
    for handle in gpu[1]:handle.close()
  c.execute('update jobs set state=?,worker_pid=NULL,child_pid=NULL,updated=?,error=? where id=?',('succeeded' if ok else 'failed',now(),error,row['id']));c.commit();status(c);log(row['id']+(' succeeded' if ok else ' failed'))
 log('Worker shutdown after current job')
def retry(job):
 c=connect();r=c.execute('select * from jobs where id=?',(job,)).fetchone();assert r and r['state']=='failed','only failed jobs may be retried';c.execute('update jobs set state="pending",error=NULL,updated=? where id=?',(now(),job));c.commit();status(c)
def recover():
 c=connect()
 for r in c.execute('select * from jobs where state="running"').fetchall():
  alive=any(pid and Path(f'/proc/{pid}').exists() for pid in [r['worker_pid'],r['child_pid']])
  if not alive:c.execute('update jobs set state="failed",error="orphaned job; verify shard hashes then retry",updated=? where id=?',(now(),r['id']))
 c.commit();status(c)
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('command',choices=['worker','submit','retry','status','recover']);ap.add_argument('value',nargs='?');a=ap.parse_args()
 if a.command=='worker':worker(a.value)
 elif a.command=='submit':submit(json.loads(Path(a.value).read_text()))
 elif a.command=='retry':retry(a.value)
 elif a.command=='recover':recover()
 else:status(connect())

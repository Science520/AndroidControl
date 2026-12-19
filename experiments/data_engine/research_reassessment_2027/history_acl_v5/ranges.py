"""Direct transport with pinned checksums and validated range boundaries."""
from acquire import *
import requests,random,threading,shutil,os,math
state=threading.local()
block=8*2**20
def piece(job,i):
 f,url,n,tag=job
 if f.exists():return 'present'
 dest=N/'ranges'/f.name
 dest.mkdir(exist_ok=True,parents=True)
 out=dest/str(i)
 lo=i*block;end=min(n,lo+block)
 if not out.exists():
  init=f.with_name(f.name+'.part')
  if init.exists() and init.stat().st_size>=end:
   with init.open('rb') as src:src.seek(lo);out.write_bytes(src.read(end-lo))
 if not hasattr(state,'s'):
  state.s=requests.Session();state.s.trust_env=False
 for trial in range(14):
  if f.exists():return 'present'
  a=lo+(out.stat().st_size if out.exists() else 0)
  if a==end:return 'ok'
  try:
   with state.s.get(url,headers={'Range':f'bytes={a}-{end-1}','Accept-Encoding':'identity'},stream=True,timeout=(20,50)) as r:
    if r.status_code in (429,503):time.sleep(max(40,int(r.headers.get('Retry-After','60'))));continue
    if r.status_code!=206 or r.headers.get('content-range')!=f'bytes {a}-{end-1}/{n}':
     print(f.name,i,'wrong range',r.status_code,r.headers.get('content-range'));time.sleep(15);continue
    with out.open('ab') as w:
     for b in r.iter_content(65536):w.write(b)
  except requests.RequestException:time.sleep(min(2**trial,20))
 return 'retry'
def run(which,count):
 js=[j for j in jobs(which) if j[2]>2**25 and not j[0].exists()]
 tasks=[(j,i) for j in js for i in range(math.ceil(j[2]/block))]
 random.Random(5101).shuffle(tasks)
 print(time.ctime(),len(tasks))
 with cf.ThreadPoolExecutor(count) as pool:
  for i,res in enumerate(cf.as_completed(pool.submit(piece,*z) for z in tasks)):
   v=res.result()
   if i%10==0 or v=='retry':print(time.ctime(),i,v)
 for f,url,n,tag in js:
  if f.exists():continue
  part=f.with_name(f.name+'.assembled')
  with part.open('wb') as w:
   for i in range(math.ceil(n/block)):
    p=N/'ranges'/f.name/str(i)
    assert p.stat().st_size==min(block,n-block*i)
    with p.open('rb') as h:shutil.copyfileobj(h,w)
  with part.open('rb') as r:assert hashlib.file_digest(r,'sha1' if len(tag)==40 else 'sha256').hexdigest()==tag
  if not f.exists():os.link(part,f)
  print('verified',f.name)
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]))

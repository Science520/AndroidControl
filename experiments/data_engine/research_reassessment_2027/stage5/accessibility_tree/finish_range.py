from pathlib import Path
import requests,json,hashlib,concurrent.futures,os,time
name='android_control-00007-of-00020'
p=Path('original')/name
src=p.with_suffix('.partial')
tmp=p.with_suffix('.ranged')
item=next(x for x in json.load(open('listing.json'))['items'] if x['name'].endswith(name))
size=int(item['size']);start=src.stat().st_size
def download(pair):
 a,b=pair
 s=requests.Session();s.trust_env=False
 for i in range(4):
  try:
   r=s.get('https://storage.googleapis.com/gresearch/'+item['name']+'?generation='+item['generation'],headers={'Range':f'bytes={a}-{b}'},timeout=45)
   assert r.status_code==206 and r.headers['Content-Range']==f'bytes {a}-{b}/{size}' and len(r.content)==b-a+1
   print(time.ctime(),a,b,flush=True);return r.content
  except Exception as exc:print(repr(exc),flush=True)
 raise RuntimeError(pair)
step=8*1024**2
if not p.exists():
 with tmp.open('xb') as out,src.open('rb') as f:
  while out.tell()<start:
   b=f.read(min(step,start-out.tell()));assert b;out.write(b)
  print('prefix',start,flush=True)
  with concurrent.futures.ThreadPoolExecutor(8) as pool:
   for b in pool.map(download,[(a,min(a+step,size)-1) for a in range(start,size,step)]):out.write(b)
 h=hashlib.file_digest(tmp.open('rb'),'sha256').hexdigest()
 assert h==json.load(open('../../../v2/acquisition/'+name+'.json'))['sha256']
 print('verified',h)
 if not p.exists():os.link(tmp,p)

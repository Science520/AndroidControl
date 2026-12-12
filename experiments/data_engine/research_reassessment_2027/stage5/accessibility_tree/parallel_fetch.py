"""Start later shards first, leave first workers to service earlier shards. No overwrites."""
import requests,hashlib,os,json,time,concurrent.futures
from pathlib import Path
def fetch(i):
 s=requests.Session();s.trust_env=False
 p=Path('original')/Path(i['name']).name
 tmp=p.with_suffix('.parallel')
 if p.exists() or p.with_suffix('.partial').exists():return
 size=int(i['size'])
 for trial in range(6):
  try:
   start=tmp.stat().st_size if tmp.exists() else 0
   if start<size:
    with s.get('https://storage.googleapis.com/gresearch/'+i['name']+'?generation='+i['generation'],headers={'Range':f'bytes={start}-'},stream=True,timeout=90) as r:
     r.raise_for_status()
     assert r.status_code==206 and r.headers['Content-Range'].startswith(f'bytes {start}-')
     with tmp.open('ab') as out:
      for chunk in r.iter_content(4194304):out.write(chunk)
   assert tmp.stat().st_size==size
   h=hashlib.file_digest(tmp.open('rb'),'sha256').hexdigest()
   assert h==json.load(open('../../../v2/acquisition/'+p.name+'.json'))['sha256']
   if not p.exists() and not p.with_suffix('.partial').exists():os.link(tmp,p)
   print(time.ctime(),p,h,flush=True);return
  except Exception as exc:print(time.ctime(),p,repr(exc),flush=True);time.sleep(4)
 raise RuntimeError(p)
items=[i for i in json.load(open('listing.json'))['items'] if '-of-00020' in i['name']]
with concurrent.futures.ThreadPoolExecutor(12) as pool:list(pool.map(fetch,items[:7:-1]))

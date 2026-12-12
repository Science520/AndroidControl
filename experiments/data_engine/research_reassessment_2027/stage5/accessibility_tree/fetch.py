from pathlib import Path
import requests,os,hashlib,concurrent.futures,subprocess,re,time
s=requests.Session();s.trust_env=False
def proto(path):
 p=Path(path)
 p.parent.mkdir(exist_ok=True,parents=True)
 if not p.exists():
  x=s.get('https://raw.githubusercontent.com/google-deepmind/android_env/main/'+path,timeout=35);x.raise_for_status()
  p.write_bytes(x.content)
 for child in re.findall('import "([^"]+)"',p.read_text()):proto(child)
 print(path,hashlib.sha256(p.read_bytes()).hexdigest(),flush=True)
proto('android_env/proto/a11y/android_accessibility_forest.proto')
subprocess.run(['protoc','--python_out=.',*map(str,Path('android_env').rglob('*.proto'))],check=True)
root='https://storage.googleapis.com/'
r=s.get(root+'storage/v1/b/gresearch/o?prefix=android_control/',timeout=30);r.raise_for_status()
Path('listing.json').write_bytes(r.content)
def fetch(i):
 p=Path('original')/Path(i['name']).name
 p.parent.mkdir(exist_ok=True)
 if p.exists():return
 temp=p.with_suffix('.partial')
 for trial in range(4):
  try:
   start=temp.stat().st_size if temp.exists() else 0
   with s.get(root+'gresearch/'+i['name']+'?generation='+i['generation'],headers={'Range':f'bytes={start}-'},stream=True,timeout=60) as response:
    response.raise_for_status()
    assert response.status_code==206 and response.headers['Content-Range'].startswith(f'bytes {start}-')
    with temp.open('ab') as f:
     for b in response.iter_content(2**22):f.write(b)
   assert temp.stat().st_size==int(i['size'])
   import json
   h=hashlib.file_digest(temp.open('rb'),'sha256').hexdigest()
   assert h==json.loads((Path('../../../v2/acquisition')/(p.name+'.json')).read_text())['sha256']
   os.link(temp,p);print(time.ctime(),p,h,flush=True);return
  except Exception as e:print(time.ctime(),p,repr(e),flush=True);time.sleep(3)
 raise RuntimeError(p)
with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(fetch,[i for i in r.json()['items'] if '-of-00020' in i['name']]))

import datetime,hashlib,json,os,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'experiments/gui_factory'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def log(message):print(now(),message,flush=True)
def sha(path):
 with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def save(path,value):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.NamedTemporaryFile(mode='w',dir=path.parent,prefix=path.name+'.',suffix='.tmp',delete=False) as f:
  json.dump(value,f,indent=2,ensure_ascii=False);f.write('\n');tmp=Path(f.name)
 os.replace(tmp,path)
def jsonl(path,rows):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix('.tmp')
 with tmp.open('w') as f:
  for r in rows:f.write(json.dumps(r,ensure_ascii=False)+'\n')
 os.replace(tmp,path)
def readl(path):
 with Path(path).open() as f:
  for l in f:
   if l.strip():yield json.loads(l)
def seal(directory,metadata):
 directory=Path(directory);files=[{'path':str(p.relative_to(directory)),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(directory.rglob('*')) if p.is_file() and p.name!='manifest.json' and not p.name.endswith('.tmp')]
 payload={**metadata,'files':files};payload['manifest_id']=digest(payload);save(directory/'manifest.json',payload)
 for row in files:os.chmod(directory/row['path'],0o444)
 os.chmod(directory/'manifest.json',0o444);return payload

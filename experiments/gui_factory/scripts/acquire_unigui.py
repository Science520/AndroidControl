import hashlib,json,requests,shutil
from common import *
meta=json.loads((BASE/'datasets/discovery/UI-MOPD--Uni-GUI-OpenMobile/metadata.json').read_text());rev=meta['sha'];repo=meta['id'];out=BASE/'datasets/unigui_sample'/rev;out.mkdir(parents=True,exist_ok=True)
assert not (out/'manifest.json').exists();files={x['rfilename']:x for x in meta['siblings']};budget=64*1024**2;downloaded=0;receipts=[]
def fetch(name):
 global downloaded
 f=files[name];p=out/name;p.parent.mkdir(parents=True,exist_ok=True)
 assert downloaded+f['size']<=budget
 url=f'https://huggingface.co/datasets/{repo}/resolve/{rev}/{name}'
 if not p.exists():
  rr=requests.get(url,stream=True,timeout=(20,90));rr.raise_for_status();n=0;tmp=p.with_suffix(p.suffix+'.part')
  with tmp.open('wb') as h:
   for b in rr.iter_content(1024**2):
    n+=len(b);assert n<=f['size'];h.write(b)
  assert n==f['size'];tmp.rename(p)
 raw=p.read_bytes();assert len(raw)==f['size'];hh=sha(p)
 if f.get('lfs'):assert hh==f['lfs']['sha256']
 else:assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==f['blobId']
 downloaded+=len(raw);receipts.append({'url':url,'path':name,'sha256':hh,'bytes':len(raw)});return p
save(out/'plan.json',{'policy':'inspect at most24 lexically ordered task.json files; choose up to4 distinct source apps, <=24 source steps per episode, complete referenced PNG set; no outputs or target labels used','budget_bytes':budget,'source_revision':rev,'split':'unassigned until an independent split protocol is registered','scope':'machine-generated source trajectories, not human approved'})
chosen=[];apps=set()
for name in sorted(x for x in files if x.endswith('/task.json'))[:24]:
 p=fetch(name);task=json.loads(p.read_text());steps=task.get('data',[]);app=task.get('app');names=[str(Path(name).parent/s['screenshot']) for s in steps]
 if app in apps or not steps or len(steps)>24 or any(n not in files for n in names):continue
 total=sum(files[n]['size'] for n in set(names));
 if total+downloaded>budget:continue
 for n in sorted(set(names)):fetch(n)
 chosen.append({'task_path':name,'app':app,'steps':len(steps)});apps.add(app);log(f'Acquired complete episode {name}: {len(steps)} steps, {downloaded} bytes total')
 if len(chosen)==4:break
assert chosen;save(out/'selected_episodes.json',chosen);save(out/'downloads.json',receipts);shutil.copyfile(BASE/'datasets/discovery/UI-MOPD--Uni-GUI-OpenMobile/README.md',out/'SOURCE_README.md');seal(out,{'dataset':'Uni-GUI-OpenMobile','revision':rev,'license':'Apache-2.0','source':'https://huggingface.co/datasets/UI-MOPD/Uni-GUI-OpenMobile','scope':'bounded complete episode sample, metadata-only inspected episodes not imported','downloaded_bytes':downloaded,'episodes':chosen});log('Uni-GUI sample complete')

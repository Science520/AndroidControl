"""Bounded, generation-pinned AITW acquisition. No model predictions used."""
import collections,hashlib,io,json,math,os,pathlib,sys,time
import requests
from PIL import Image
from androidcontrol_annotation.sources import media_url,verify_download,iter_shard,decode
ROOT=pathlib.Path(__file__).resolve().parents[4]
OUT=pathlib.Path(__file__).resolve().parents[1]
def save(p,x): p.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
def sha(p): return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def log(s): print(time.strftime('%FT%TZ',time.gmtime()),s,flush=True)
def main():
 items=json.loads((OUT/'evidence/aitw_general.json').read_text())['items']
 splits=json.loads((OUT/'evidence/standard.json').read_text()); lookup={str(e):s for s,es in splits.items() for e in es}
 splitobj=next(o for o in json.loads((OUT/'evidence/aitw_splits.json').read_text())['items'] if o['name'].endswith('standard.json'));verify_download(OUT/'evidence/standard.json',splitobj)
 # Fixed engineering budget established before any predictions. Whole shards only.
 budget=2*1024**3; receipts=[]; episodes=collections.defaultdict(list); total=0
 images=OUT/'data/images';images.mkdir(exist_ok=True)
 for obj in items:
  if int(obj['size'])<22:continue
  if total+int(obj['size'])>budget:break
  dest=OUT/'data'/obj['name'].rsplit('/',1)[1]
  if not dest.exists():
   part=dest.with_suffix('.part')
   with requests.get(media_url(obj),stream=True,timeout=(30,90)) as r:
    r.raise_for_status()
    with part.open('wb') as f:
     for b in r.iter_content(1024*1024):f.write(b)
   verify_download(part,obj);os.rename(part,dest)
  verify_download(dest,obj);total+=dest.stat().st_size
  receipts.append({'object':obj,'path':str(dest.relative_to(ROOT)),'sha256':sha(dest),'full_object_verified':True})
  for idx,payload in enumerate(iter_shard(dest,10000000)):
   d,_=decode(payload);one=lambda k:d[k][0];txt=lambda k:one(k).decode('utf8')
   ep=txt('episode_id');split=lookup.get(ep)
   if split not in ('train','validation','test'):raise ValueError('missing official split')
   raw=one('image/encoded');rawhash=hashlib.sha256(raw).hexdigest();w,ht=one('image/width'),one('image/height');assert len(raw)==w*ht*one('image/channels');im=Image.frombytes('RGB',(w,ht),raw);buf=io.BytesIO();im.save(buf,format='PNG');png=buf.getvalue();h=hashlib.sha256(png).hexdigest()
   assert (w,ht)==(one('image/width'),one('image/height'))
   # Original test retained only as provenance/hash exclusions; no extracted image or instruction.
   row={'episode_id':ep,'step_id':one('step_id'),'episode_length':one('episode_length'),'split':split,'screenshot_sha256':h,'raw_rgb_sha256':rawhash,'source_record_sha256':hashlib.sha256(payload).hexdigest(),'source_object':obj['name'],'source_record_index':idx}
   if split!='test':
    f=images/(h+'.png')
    if not f.exists():f.write_bytes(png)
    a={'action_type':one('results/action_type'),'yx_touch':d['results/yx_touch'],'yx_lift':d['results/yx_lift'],'type_action':txt('results/type_action')}
    assert a['action_type'] in (3,4,5,6,7,10,11)
    if a['action_type']==4:assert all(math.isfinite(v) and 0<=v<=1 for v in a['yx_touch']+a['yx_lift'])
    instruction=txt('goal_info');assert instruction.strip()
    row.update(dataset_id='aitw_general',source_id=f'{ep}:{row["step_id"]}',pool='A_original_human_trajectory',instruction=instruction,instruction_sha256=hashlib.sha256(instruction.encode()).hexdigest(),action=a,screenshot=str(f.relative_to(ROOT)),width=w,height=ht,app_id=txt('current_activity').split('/')[0],license='CC-BY-4.0',provenance={'human_approved_by_this_project':False,'authority':'AITW human demonstration','coordinate_convention':'normalized y,x; original floats preserved','accessibility_tree':None})
   episodes[ep].append(row)
  save(OUT/'data/download_manifest.progress.json',{'bytes':total,'receipts':receipts})
  complete=sum(sorted(r['step_id'] for r in rs)==list(range(rs[0]['episode_length'])) for rs in episodes.values())
  log(f'shard={dest.name} bytes={total} episodes_seen={len(episodes)} complete={complete}')
  if complete>=1500:break
 save(OUT/'data/download_manifest.json',{'budget_bytes':budget,'bytes':total,'receipts':receipts,'split_file_sha256':sha(OUT/'evidence/standard.json')})
 valid={};rejected={}
 for ep,rs in episodes.items():
  rs.sort(key=lambda x:x['step_id'])
  if [r['step_id'] for r in rs]!=list(range(rs[0]['episode_length'])):rejected[ep]='incomplete_or_duplicate_step';continue
  if len({r['split'] for r in rs})!=1 or len({r['episode_length'] for r in rs})!=1:raise ValueError('inconsistent episode')
  valid[ep]=rs
 # Exact screenshot leakage: quarantine whole train/validation episode if image occurs in another split.
 byhash=collections.defaultdict(set)
 for ep,rs in episodes.items():
  for r in rs:byhash[r['screenshot_sha256']].add(r['split'])
 for ep,rs in list(valid.items()):
  if rs[0]['split']!='test' and any(len(byhash[r['screenshot_sha256']])>1 for r in rs):rejected[ep]='cross_split_exact_image';del valid[ep]
 for split in ('train','validation'):
  rows=[r for rs in valid.values() if rs[0]['split']==split for r in rs]
  with (OUT/f'data/{split}.jsonl').open('w') as f:
   for r in rows:f.write(json.dumps(r,ensure_ascii=False)+'\n')
 save(OUT/'data/test_exclusions.json',{'episodes':{ep:[{'step_id':r['step_id'],'screenshot_sha256':r['screenshot_sha256']} for r in rs] for ep,rs in episodes.items() if rs[0]['split']=='test'},'policy':'no test screenshots extracted or test instructions exported; source shard archived only'})
 summary={'complete_source_episodes':sum(sorted(r['step_id'] for r in rs)==list(range(rs[0]['episode_length'])) for rs in episodes.values()),'source_episodes_seen':len(episodes),'eligible_episode_counts':dict(collections.Counter(rs[0]['split'] for rs in valid.values())),'eligible_step_counts':dict(collections.Counter(r['split'] for rs in valid.values() for r in rs)),'quarantined_episodes':rejected,'download_bytes':total,'gate':'pending_near_duplicate_and_reserved_image_audit','training_started':False}
 save(OUT/'data/acquisition_summary.json',summary);log(summary)
if __name__=='__main__':main()

"""Source/split eligibility; conservative duplicate quarantine, no model labels."""
import collections,hashlib,json,pathlib,time,io
import imagehash,numpy as np
from PIL import Image
from androidcontrol_annotation.sources import iter_shard,decode
OUT=pathlib.Path(__file__).resolve().parents[1];ROOT=OUT.parents[2]
def log(s):print(time.strftime('%FT%TZ',time.gmtime()),s,flush=True)
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def fingerprint(im):return str(imagehash.dhash(im.convert('RGB'),hash_size=16))
def main():
 rows=[json.loads(l) for split in ['train','validation'] for l in (OUT/f'data/{split}.jsonl').read_text().splitlines()]
 test=json.loads((OUT/'data/test_exclusions.json').read_text())['episodes'];test_ids=set(test)
 fp={};group={};blocked=set();reasons=collections.Counter()
 for i,r in enumerate(rows):
  p=ROOT/r['screenshot'];assert sha(p)==r['screenshot_sha256'];im=Image.open(p);assert im.size==(r['width'],r['height']);assert hashlib.sha256(im.convert('RGB').tobytes()).hexdigest()==r['raw_rgb_sha256']
  assert hashlib.sha256(r['instruction'].encode()).hexdigest()==r['instruction_sha256'];assert r['pool']=='A_original_human_trajectory';assert r['episode_id'] not in test_ids
  r['perceptual_dhash']=fingerprint(im);fp[r['screenshot_sha256']]=r['perceptual_dhash'];group[r['screenshot_sha256']]=r['split']
  if i%500==0:log(f'eligible image checks {i}/{len(rows)}')
 # Test contents used exclusively for contamination fingerprints, never labels or model input.
 test_fp=set()
 for receipt in json.loads((OUT/'data/download_manifest.json').read_text())['receipts']:
  for payload in iter_shard(ROOT/receipt['path'],10000000):
   d,_=decode(payload)
   if d['episode_id'][0].decode() in test_ids:
    im=Image.frombytes('RGB',(d['image/width'][0],d['image/height'][0]),d['image/encoded'][0]);test_fp.add(fingerprint(im))
 log(f'test exclusion fingerprints={len(test_fp)}')
 # Prior reserved/source images: read only non-test AndroidControl training images.
 protected=set()
 for p in (ROOT/'data/canonical/episodes').glob('*.json'):
  e=json.loads(p.read_text())
  # All locally imported official train episodes were previously reserved.
  # Membership is checked separately using frozen official splits.
  if str(e.get('episode_id')) not in reserved:continue
  for im in e.get('images',[]):
   h=im.get('sha256',im.get('image_sha256'));q=ROOT/'data/media/images'/f'{h}.png'
   if q.exists():protected.add(fingerprint(Image.open(q)))
 # Hamming <= 4/256 is an exclusion heuristic, not semantic equivalence.
 # Brute-force blocked vector batches are sufficient for bounded acquisition.
 def near(a,bs):
  x=int(a,16);return any((x^int(b,16)).bit_count()<=4 for b in bs)
 val={r['perceptual_dhash'] for r in rows if r['split']=='validation'}
 for r in rows:
  other=test_fp|protected|(val if r['split']=='train' else set())
  if near(r['perceptual_dhash'],other):blocked.add(r['episode_id']);reasons[r['split']]+=1
 accepted=[r for r in rows if r['episode_id'] not in blocked]
 eps=collections.defaultdict(list)
 for r in accepted:eps[r['episode_id']].append(r)
 for rs in eps.values():
  rs.sort(key=lambda r:r['step_id']);assert [r['step_id'] for r in rs]==list(range(rs[0]['episode_length']))
  for i,r in enumerate(rs):r['next_screenshot']=rs[i+1]['screenshot'] if i+1<len(rs) else None
 for split in ['train','validation']:
  with (OUT/f'data/eligible_{split}.jsonl').open('w') as f:
   for r in accepted:
    if r['split']==split:f.write(json.dumps(r,ensure_ascii=False)+'\n')
 counts=collections.Counter(r['split'] for r in accepted);ec=collections.Counter(rs[0]['split'] for rs in eps.values())
 # Engineering smoke/bounded-B1 gate; not a claim of benchmark or scaling adequacy.
 gate=counts['train']>=128 and counts['validation']>=16 and ec['train']>=10 and ec['validation']>=3
 report={'passed':gate,'minimum_preregistered':{'train_steps':128,'validation_steps':16,'train_episodes':10,'validation_episodes':3},'steps':dict(counts),'episodes':dict(ec),'quarantined_near_duplicate_episodes':sorted(blocked),'test_fingerprints':len(test_fp),'reserved_fingerprints':len(protected),'duplicate_rule':'dHash256 Hamming<=4: train quarantined against validation,test,reserved; validation quarantined against test,reserved; whole episodes removed','limitations':'perceptual hash is not exhaustive semantic duplicate detection; no app interaction verification; high-level goals may be partially observable','files':{s:sha(OUT/f'data/eligible_{s}.jsonl') for s in ['train','validation']},'official_test_evaluation':'not run','pool_B':'reserved independent grounding sets, excluded','pool_C':'UniGUI and teacher outputs excluded'}
 save(OUT/'data/eligibility.json',report);log(report)
if __name__=='__main__':
 # Explicit reserved episode union frozen before new acquisition. No official-test images read.
 reserved=set('115 15 195 215 316 35 356 416 617 717 75 778 818 958 978 998 1018 1058 135 255 276 477 557 738 798 858 155 537 517 437 95 457 758 336 396'.split());main()

import collections,json,math
from common import *
from adapters import androidcontrol,amex_sample,unigui_sample,validate_row
O=BASE/'datasets/unified_v2';assert not (O/'manifest.json').exists();O.mkdir(parents=True,exist_ok=True)
p=json.loads((ROOT/'experiments/remote_a100/prospective-grounding-20261114T153500Z/candidate_manifest.json').read_text())
excluded=set(p['excluded_pilot_episode_ids']+p['excluded_previous_dev_episode_ids']+[e['episode_id'] for e in p['examples']]);duplicate_exclusions={x.removeprefix('sha256-') for x in p['excluded_duplicate_cluster_ids']}
# Add all screenshots in held-out episodes; never read their evaluator target labels.
for f in (ROOT/'data/canonical/episodes').glob('*.json'):
 e=json.loads(f.read_text())
 if e['episode_id'] in excluded:duplicate_exclusions.update(x['image_sha256'] for x in e['images'])
log('1/4 exclude all existing pilot/development episodes and exact duplicate clusters')
rows=[];quarantine=[]
for r in androidcontrol():
 if r['episode_id'] in excluded or r['screenshot']['sha256'] in duplicate_exclusions or (r['next_screenshot'] and r['next_screenshot']['sha256'] in duplicate_exclusions):
  quarantine.append({'source_id':r['source_id'],'episode_id':r['episode_id'],'reason':'reserved_episode_or_exact_image'});continue
 rows.append(validate_row(r))
rev=json.loads((BASE/'datasets/discovery/Yuxiang007--AMEX/metadata.json').read_text())['sha'];amex=BASE/'datasets/amex_sample'/rev
assert (amex/'manifest.json').exists()
for r in amex_sample(amex):
 if r['screenshot']['sha256'] in duplicate_exclusions:raise ValueError('AMEX overlaps protected image')
 rows.append(validate_row(r))
urev=json.loads((BASE/'datasets/discovery/UI-MOPD--Uni-GUI-OpenMobile/metadata.json').read_text())['sha']
for r in unigui_sample(BASE/'datasets/unigui_sample'/urev):
 if r['screenshot']['sha256'] in duplicate_exclusions:raise ValueError('UniGUI overlaps protected image')
 rows.append(validate_row(r))
log(f'2/4 unified records {len(rows)}, reserved exclusions {len(quarantine)}')
# Quarantine whole connected episodes if any exact shared screenshot spans source splits.
by_image=collections.defaultdict(list)
for r in rows:by_image[r['screenshot']['sha256']].append(r)
conflict_eps=set()
for rr in by_image.values():
 if len({r['split'] for r in rr})>1:conflict_eps.update((r['dataset_id'],r['episode_id']) for r in rr)
safe=[]
for r in rows:
 if (r['dataset_id'],r['episode_id']) in conflict_eps:quarantine.append({'source_id':r['source_id'],'episode_id':r['episode_id'],'reason':'cross_split_image_duplicate'})
 else:safe.append(r)
jsonl(O/'records.jsonl',safe);save(O/'quarantine.json',quarantine);save(O/'split_guard.json',{'excluded_androidcontrol_episodes':sorted(excluded),'excluded_image_hashes':sorted(duplicate_exclusions),'cross_split_duplicate_episodes':sorted(conflict_eps),'official_splits_preserved':True,'amex_sample_split':'unassigned; representation only, excluded from student training and held-out evaluation'})
# Fixed representative subset: up to 128 source records, round-robin episodes, source order.
by_ep=collections.defaultdict(list)
for r in safe:
 if r['split'] in ['train','unassigned'] and r['instruction'] and r['action']:by_ep[(r['dataset_id'],r['episode_id'])].append(r)
selected=[]
for i in range(max([len(v) for v in by_ep.values()],default=0)):
 for key in sorted(by_ep):
  rr=sorted(by_ep[key],key=lambda r:r['step_id'])
  if i<len(rr) and len(selected)<128:selected.append(rr[i])
assert selected;jsonl(O/'pilot.jsonl',selected)
summary={'records':len(safe),'pilot_records':len(selected),'episodes':len(by_ep),'source_split_counts':dict(collections.Counter(r['dataset_id']+':'+r['split'] for r in safe)),'pilot_episode_counts':dict(collections.Counter(r['dataset_id']+':'+r['episode_id'] for r in selected)),'quarantined':len(quarantine),'instruction_policy':'exact source strings; no merge by similarity','selection':'deterministic round-robin episode, max128, train/unassigned only; no model outputs','created_at':now()};save(O/'summary.json',summary)
log('3/4 validate original records/images, raw action preservation and split invariants')
assert len({r['source_id'] for r in safe})==len(safe)
for r in safe:validate_row(r)
log('4/4 seal common-schema manifest');seal(O,{'kind':'source-preserving-unified-v1','adapter_sha256':sha(BASE/'scripts/adapters.py'),'summary':summary});log(str(summary))

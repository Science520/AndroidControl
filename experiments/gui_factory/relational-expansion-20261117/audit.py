from pathlib import Path
import json,hashlib,importlib.util,collections,os,shutil
from collections import Counter,defaultdict
D=Path(__file__).resolve().parent;R=D.parents[2];F=D.parent;B=F/'learning-20261117-b1-full';V=F/'learning-20261117-v2'
def read(p):return json.loads(p.read_text())
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def rows(p):return [json.loads(l) for l in p.read_text().splitlines()]
def save(n,x):(D/n).write_text(json.dumps(x,indent=2)+'\n')
old=read(V/'data/download_manifest.json');receipts=old['receipts'];catalog={x['name']:x for x in read(D/'current_catalog.json')['items'] if 'general-' in x['name']};assert len(catalog)==321
print('Checking all retained source payloads against frozen receipts and current official object generations',flush=True)
for i,x in enumerate(receipts):
 obj=x['object'];cur=catalog.pop(obj['name']);assert all(obj[k]==cur[k] for k in ['generation','size','md5Hash','crc32c']);assert sha(R/x['path'])==x['sha256']
 if i%10==0:print('checked',i+1,flush=True)
acq={'downloaded_new_shards':0,'new_payload_bytes':0,'training_only_shards_verified':0,'reason':'No confirmed personal quota and no train-only designation in official General catalog. Split map is per episode.','historical_bytes':old['bytes'],'verified_receipts':receipts,'remaining_objects':list(catalog.values()),'catalog_sha256':sha(D/'current_catalog.json'),'standard_split_sha256':sha(V/'evidence/standard.json'),'new_complete_episodes':0,'new_eligible_actions':0};save('acquisition_manifest.json',acq);(D/'acquisition_manifest.json').chmod(0o444)
tr=rows(B/'data/eligible_train.jsonl');val=rows(B/'data/eligible_validation.jsonl');sc=read(V/'data/acquisition_summary.json');ec=read(V/'data/eligibility.json');qt=Counter(sc['quarantined_episodes'].values());nbytes=sum(int(x['size']) for x in catalog.values());apps=Counter(x['app_id'] for x in tr)
(D/'dataset_expansion_report.md').write_text(f'''# AITW General expansion audit
Fresh Google Cloud Storage object metadata, cross-checked against all 46 retained generation-pinned hashes: **275 uncollected objects, {nbytes:,} listed bytes**, including shard 00000 (21 bytes). None is designated train-only. These are available object listings, not 275 confirmed training shards. Source: [official catalog](https://storage.googleapis.com/storage/v1/b/gresearch/o?prefix=android-in-the-wild%2Fgeneral%2F). The official standard split assigns episodes, not filenames. Remaining eligible counts cannot be extrapolated from bytes.

**Downloaded this round: 0 payload bytes; 0 new complete episodes; 0 newly eligible actions.** The prior 2 GiB source cap was not renewed. Personal quota could not be confirmed: no quota/lfs/mmlsquota utility available, and shared filesystem free space is not a personal allocation. Next acquisition requires confirmed remaining personal bytes, an explicit cap including decoded images, and a train-filtered stream or sanctioned transient mixed-shard access that discards non-training payloads before label extraction.

Historical holdings: {old['bytes']:,} compressed bytes, 1,805 episodes seen, 1,154 complete across splits. First-stage quarantines: {dict(qt)}; {len(ec['quarantined_near_duplicate_episodes'])} whole episodes subsequently excluded by the near-duplicate/protected screen rules. The retained training pool is 478 actions, 53 episodes, 456 distinct screenshots, {len(apps)} observed app IDs. Training app counts: {dict(apps)}. Training action counts: {dict(Counter(r['action']['action_type'] for r in tr))} (3=text, 4=gesture, 5=back, 6=home, 7=enter, 10=complete, 11=impossible). Validation remains separate: 49 actions in 5 episodes. These are retained counts, not expansion gains. CC-BY-4.0; original goals, source object generations and checksums remain attributable in the manifest. No held-out labels or pilot annotations used for mining.
''')
print('Testing exact-budget instruction selection with frozen HiGHS implementation',flush=True)
spec=importlib.util.spec_from_file_location('feas',V/'operations/selection_feasibility.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
byid={r['source_id']:r for r in tr};ins=defaultdict(set)
for r in tr:ins[r['screenshot_sha256']].add(r['instruction_sha256'])
ref=[dict(image=x['screenshot_sha256'],step=x['optimizer_step'],tokens=x['nonpadding_tokens'],instruction_hash=byid[x['source_id']]['instruction_sha256']) for x in rows(B/'runs/b1/exposures.jsonl')]
assert max(map(len,ins.values()))==1
candidates=[dict(r,slot=i) for i,r in enumerate(ref)];res=[m.solve(ref,candidates,b) for b in [False,True]]
assert res[0]['feasible'] and res[1]['status']==2
save('relational_feasibility_v2.json',{'source_schedule_sha256':sha(B/'runs/b1/exposures.jsonl'),'approved_new_variants':0,'eligible_screens':len(ins),'reference_examples':len(ref),'tokens':sum(r['tokens'] for r in ref),'updates':len({r['step'] for r in ref}),'reference_status':res[0]['status'],'distinct_status':res[1]['status'],'message':res[1]['message'],'formal_conflict':'For each slot j all eligible alternatives on that screenshot have the same instruction h_j. Therefore sum_jc x_jc * 1[h_c != h_j] = 0, contradicting the required >=1. This holds before token constraints.','methods':{k:'no identifiable comparison' for k in ['random','quality','difficulty','embedding_diversity','pair_preserving','exact_weasel','relational_utility']},'decision':'no training; await independent review and re-solve with measured tokens and genuinely different selected instruction multisets'})
print('Independent validation eligibility inventory',flush=True)
old_ids={p['episode_id'] for p in rows(B/'runs/b1/selected_predictions.jsonl')};available={r['episode_id'] for r in val}-old_ids;assert not available
save('independent_validation_manifest.json',{'eligible_episodes':sorted(available),'episodes_previously_used_for_selection':sorted(old_ids),'new_actions':0,'status':'not populated'})

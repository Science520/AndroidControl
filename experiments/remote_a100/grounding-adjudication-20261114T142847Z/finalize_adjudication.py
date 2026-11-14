import datetime,hashlib,json,re
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[2]
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def log(s): print(datetime.datetime.now(datetime.timezone.utc).isoformat(),s,flush=True)
log('Stage 1: verify original evidence unchanged after report completion')
prior=json.loads((O/'source_hashes_before.json').read_text());extra=json.loads((O/'additional_source_hashes.json').read_text())
assert all(sha(R/p)==h for p,h in {**prior,**extra}.items())
report=(O/'grounding_adjudication_report.md').read_text();rows=json.loads((O/'all_examples.json').read_text())
for r in rows:
 assert f'### Task {r["task_id"]} —' in report
 assert r['instruction'] in report
 assert str(r['box']) in report and str(r['original_point']) in report
 assert sha(O/'screenshots'/f'task-{r["task_id"]}.png')==r['image_sha256']
for dest in re.findall(r'\]\(([^)]+)\)',report):
 if not dest.startswith('https://'):assert (O/dest).exists(),dest
log('Stage 2: report covers all ten exact instructions/boxes/points; copied screenshots and local links verified')
entry='''\n## 2026-11-14 14:30 UTC — grounding adjudication reproduced in new directory
- **Completed:** Rechecked all original screenshots and reproduced source-record checks from the prior adjudication; reviewed source records for all ten development examples; seven exact-box hits are genuine visible target hits. Task 58 has independent clickable-row and recorded-transition evidence; Task 61 selects a background icon above the intended foreground more icon; Task 62 shares a clickable row with Easy checkbox but label-tap effect remains unresolved.
- **Files:** experiments/remote_a100/grounding-adjudication-20261114T142847Z/grounding_adjudication_report.md and accompanying source extracts, verification scripts/logs, hashes and all_examples.json.
- **Validation:** All 192 previous-run files and 50 additional source files unchanged; ten original raw records/instructions/images and human annotation hashes verified. Frozen V2 result remains 10/10 valid, 7/10 hits; no boxes, responses, screenshots or historical metrics changed.
- **Decision:** V2 suitable as a frozen candidate for fresh independent development validation; sealed 19-group pilot remains on hold pending prospective criteria and control-region policy. No inference, downloads, training, GPU commands, app replay or Pancancer/process changes.
'''
assert len(extra)==50
project=R/'PROJECT.md'
if 'grounding-adjudication-20261114T142847Z/grounding_adjudication_report.md' not in project.read_text():
 with project.open('a') as f:f.write(entry)
log('Stage 3: appended project tracking entry')
result={'status':'passed','prior_files_unchanged':len(prior),'additional_sources_unchanged':len(extra),'copied_screenshots_verified':10,'report_examples_verified':10,'local_links_verified':True,'inference_rerun':False,'gpu_commands_run':False,'annotations_changed':False,'metrics_changed':False,'completed_at':datetime.datetime.now(datetime.timezone.utc).isoformat()}
(O/'final_validation.json').write_text(json.dumps(result,indent=2)+'\n')
files=[{'path':str(p.relative_to(O)),'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(O.rglob('*')) if p.is_file() and p.name not in ('artifact_manifest.json','finalize.log')]
(O/'artifact_manifest.json').write_text(json.dumps({'files':files,'excluded':['artifact_manifest.json','finalize.log (active execution log)']},indent=2)+'\n')
log(f'Complete: {len(files)} adjudication artifacts sealed; previous evidence preserved')

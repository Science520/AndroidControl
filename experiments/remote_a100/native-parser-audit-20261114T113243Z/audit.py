from pathlib import Path
import json,hashlib,shutil,csv,math,datetime,importlib.util,subprocess,textwrap
from parser_v2 import audit,VERSION
R=Path(__file__).resolve().parent;ROOT=Path.cwd();OLD=ROOT/'experiments/remote_a100/native-eval-20261114T112308Z'
def sha(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def save(n,x):(R/n).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
def log(x):print(datetime.datetime.now(datetime.timezone.utc).isoformat(),x,flush=True)
log('Stage 1 verify and preserve previous evidence')
for x in json.loads((OLD/'artifact_manifest.json').read_text())['files']:assert sha(OLD/x['path'])==x['sha256']
shutil.copytree(OLD,R/'preserved');(R/'preserved/private').chmod(0o700)
original_files=[{'path':str(p.relative_to(OLD)),'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(OLD.rglob('*')) if p.is_file()]
for x in original_files:assert sha(R/'preserved'/x['path'])==x['sha256']
save('preservation_manifest.json',original_files)
log(f'Preserved {len(original_files)} files; source manifest verified')
spec=importlib.util.spec_from_file_location('v1',R/'preserved/native_protocol.py');v1=importlib.util.module_from_spec(spec);spec.loader.exec_module(v1)
log('Stage 2 adversarial parser and coordinate tests (no ground truth read)')
valid=['{"point_2d":[280,420]}','```json\n{"point_2d":[280,420]}\n```',' \n```json\r\n{"point_2d":[0,0]}\r\n```\n','{"point_2d":[671.99,1483.99]}']
invalid=['```json\n{"point_2d":[1,2]}\n``` extra','intro\n```json\n{"point_2d":[1,2]}\n```','```json\n{"point_2d":[1,2]}\n```\n```json\n{}\n```','{"point_2d":[1,2]} {}','{"point_2d":[1,2],"point_2d":[3,4]}','```json\n{"point_2d":[1,2],"point_2d":[3,4]}\n```','{"point_2d":[NaN,1]}','{"point_2d":[Infinity,1]}','{"point_2d":[true,1]}','{"point_2d":["1",2]}','{"point_2d":[672,1]}','{"point_2d":[1,1484]}','{"point_2d":[-1,1]}','{"point_2d":[1,2],"reason":"x"}','[]','{"point_2d":[1]}','{"point_2d":[1,2,3]}','```\n{"point_2d":[1,2]}\n```','```python\n{"point_2d":[1,2]}\n```','{"point_2d":[1,2],}','{"point_2d":[1e999,2]}']
for raw in valid:assert audit(raw,[672,1484],[1080,2400])['output_valid'],raw
for raw in invalid:assert not audit(raw,[672,1484],[1080,2400])['output_valid'],raw
for pw,ph,ow,oh in [(672,1484,1080,2400),(560,840,560,840),(100,200,1000,400),(400,300,600,1000)]:
 for x,y in [(0,0),(.25,.75),(.999,.999)]:
  p=audit(json.dumps({'point_2d':[x*pw,y*ph]}),[pw,ph],[ow,oh]);assert p['output_valid'];assert abs(p['original_point'][0]-x*ow)<1e-9 and abs(p['original_point'][1]-y*oh)<1e-9
save('parser_tests.json',{'valid_cases_passed':len(valid),'invalid_cases_rejected':len(invalid),'coordinate_landmarks_passed':12})
save('protocol_v2.json',{'version':VERSION,'parser_sha256':sha(R/'parser_v2.py'),'source_v1_protocol_sha256':sha(R/'preserved/native_protocol.py'),'fence':'exactly ```json followed by LF or CRLF, single JSON object, newline and closing ```; surrounding ASCII whitespace allowed','bare_json_allowed':True,'duplicate_keys_allowed':False,'coordinate_convention':'absolute processed-image pixels; half-open bounds; independent x/y rescaling to original','model_prompt_changed':False,'inference_rerun':False,'status':'retrospective parser adapter; fresh validation still required'})
log('Stage 3 parse all saved responses before accessing targets')
preds=[json.loads(x) for x in (R/'preserved/predictions.jsonl').read_text().splitlines()];inputs={x['example_id']:x for x in map(json.loads,(R/'preserved/model_inputs.jsonl').read_text().splitlines())};assert len(preds)==10;audits=[]
for p in preds:
 inp=inputs[p['example_id']];assert sha(R/'preserved'/inp['image'])==p['image_sha256']==inp['image_sha256'];assert p['original_size']==inp['original_size'];assert p['processed_size']==inp['expected_processed_size'];assert p['rendered_prompt_sha256']==inp['expected_rendered_prompt_sha256'];g=p['image_grid_thw'];assert p['processed_size']==[g[2]*14,g[1]*14]
 expected=v1.PROMPT.format(instruction=inp['instruction'],width=p['processed_size'][0],height=p['processed_size'][1]);assert expected==p['prompt']
 try:replayed=v1.parse(p['raw_response'],tuple(p['processed_size']),tuple(p['original_size']))
 except (ValueError,TypeError,OverflowError):replayed=None
 assert replayed==p['parsed']
 result=audit(p['raw_response'],p['processed_size'],p['original_size']);result.update(example_id=p['example_id'],original_size=p['original_size'],processed_size=p['processed_size'],image_sha256=p['image_sha256'],v1_result={'json_valid':p['json_valid'],'parsed':p['parsed'],'parse_error':p['parse_error']},prompt_sha256=hashlib.sha256(p['prompt'].encode()).hexdigest());audits.append(result)
(R/'parser_audit.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in audits))
log(f'Parsed {sum(x["output_valid"] for x in audits)}/10 outputs; now loading frozen targets in scorer')
manifest=json.loads((R/'preserved/development_dataset_manifest.json').read_text());assert sha(R/'preserved/ground_truth.evaluator_only.jsonl')==manifest['ground_truth_sha256']
truth={x['example_id']:x for x in map(json.loads,(R/'preserved/ground_truth.evaluator_only.jsonl').read_text().splitlines())};assert set(truth)=={x['example_id'] for x in audits}
rows=[]
for a in audits:
 t=truth[a['example_id']];b=t['box'];point=a['original_point'];hit=False;distance=None
 if a['output_valid']:
  x,y=point;hit=b[0]<=x<b[2] and b[1]<=y<b[3];distance=math.hypot(max(b[0]-x,0,x-b[2]),max(b[1]-y,0,y-b[3]))
 rows.append({'task_id':t['task_id'],'example_id':a['example_id'],'episode_id':t['episode_id'],'contrast':t['contrast'],'v1_json_valid':a['v1_result']['json_valid'],'outer_json_fence':a['recognized_single_outer_json_fence'],'v2_json_valid':a['json_valid'],'v2_output_valid':a['output_valid'],'normalization_applied':a['normalization_applied'],'processed_x':a['parsed_json']['point_2d'][0] if a['output_valid'] else None,'processed_y':a['parsed_json']['point_2d'][1] if a['output_valid'] else None,'original_x':point[0] if point else None,'original_y':point[1] if point else None,'hit':hit,'distance_pixels':distance})
with (R/'per_example_results.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
n=len(rows);nv=sum(x['v2_output_valid'] for x in rows);hits=sum(x['hit'] for x in rows);metrics={'examples':n,'episodes':len({x['episode_id'] for x in rows}),'v1_json_valid':sum(x['v1_json_valid'] for x in rows),'v1_output_valid':sum(x['v1_result']['parsed'] is not None for x in audits),'v2_json_valid':sum(x['v2_json_valid'] for x in rows),'v2_output_valid':nv,'recovered_predictions':sum(x['output_valid'] and x['v1_result']['parsed'] is None for x in audits),'target_hits':hits,'hit_rate_among_valid':hits/nv if nv else None,'overall_hit_rate':hits/n,'overall_output_validity':nv/n,'mean_point_to_target_distance_valid_only':sum(x['distance_pixels'] for x in rows if x['v2_output_valid'])/nv if nv else None,'inference_rerun':False,'localization_improvement_claimed':False,'full_pilot_ready':False};save('metrics.json',metrics)
log('Stage 4 render original-image overlays')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image
(R/'grounding_overlays').mkdir();fig,axes=plt.subplots(2,5,figsize=(15,13),layout='constrained')
for i,row in enumerate(rows):
 b=truth[row['example_id']]['box'];im=Image.open(R/'preserved'/inputs[row['example_id']]['image'])
 def draw(ax):
  ax.imshow(im,extent=(0,im.width,im.height,0));ax.add_patch(Rectangle((b[0],b[1]),b[2]-b[0],b[3]-b[1],fill=False,edgecolor='#00bd70',linewidth=2))
  if row['v2_output_valid']:
   x,y=row['original_x'],row['original_y'];ax.plot(x,y,marker='x',color='#ee0055',markersize=9,markeredgewidth=2);nearest=[min(max(x,b[0]),b[2]),min(max(y,b[1]),b[3])];ax.plot([x,nearest[0]],[y,nearest[1]],'--',color='#ee0055',linewidth=1)
  ax.set_xlim(0,im.width);ax.set_ylim(im.height,0);ax.set_aspect('equal');ax.axis('off');d=f'{row["distance_pixels"]:.2f}px' if row['v2_output_valid'] else 'undefined';ax.set_title(f'Task {row["task_id"]}: {"HIT" if row["hit"] else "MISS"}\nDistance {d}',fontsize=10)
 draw(axes.flat[i]);f,ax=plt.subplots(figsize=(5,11),layout='constrained');draw(ax);f.suptitle(textwrap.fill(inputs[row['example_id']]['instruction'],55),fontsize=10);f.savefig(R/'grounding_overlays'/f'task-{row["task_id"]}.png',dpi=160);f.savefig(R/'grounding_overlays'/f'task-{row["task_id"]}.svg');plt.close(f)
 log(f'Task {row["task_id"]}: hit={row["hit"]}, distance={row["distance_pixels"]:.3f}px')
fig.suptitle('V2 parser audit of saved outputs — green: human target; magenta: recovered model point\nNo inference rerun; original screenshots and human rectangles unchanged',fontsize=14);fig.savefig(R/'grounding_overlays/overview.png',dpi=160);fig.savefig(R/'grounding_overlays/overview.svg');plt.close(fig)
comparison=[]
for a in audits:comparison.append(f'## {a["example_id"]}\n\nOriginal raw text (JSON string encoding preserves all characters):\n\n    {json.dumps(a["raw_text"])}\n\nV1: invalid. V2 normalization: {a["normalization_applied"]}. Parsed object: `{json.dumps(a["parsed_json"])}`. Valid: {a["output_valid"]}.\n')
(R/'raw_response_comparison.md').write_text('# Raw response audit\n\n'+'\n'.join(comparison))
table='\n'.join(f'| {x["task_id"]} | {x["contrast"]} | ({x["processed_x"]}, {x["processed_y"]}) | ({x["original_x"]:.2f}, {x["original_y"]:.2f}) | {x["hit"]} | {x["distance_pixels"]:.2f} |' for x in rows)
report=f'''# Qwen native grounding parser audit

**V2 recovered {nv}/{n} outputs; {hits}/{nv} valid predictions hit the frozen human targets ({hits/nv:.0%}).** No inference was rerun. V1 historical strict validity remains 0/10 and its artifacts remain unchanged. Recovery changes serialization acceptance, not the model's locations.

## Evidence and input separation
Copied and SHA256-verified the complete previous run ({len(original_files)} files), including raw responses, prompt text/hashes, source images, original private task exports and frozen evaluator boxes. Original saved artifact manifest passed verification. Per-example prompts reconstruct exactly from the frozen template plus original instruction and processor dimensions. The user-added Label Studio explanations are evaluator-side metadata; they were **not model inputs**. No source action, tree, target coordinates or annotation explanation was inserted into model input. Original reviewer IDs/timestamps and annotations remain preserved; no Label Studio write or API mutation occurred.

## Declared Protocol v2
Version `{VERSION}`, parser SHA256 `{sha(R/'parser_v2.py')}`. Accept bare JSON or exactly one outer Markdown fence tagged lowercase `json`, using LF/CRLF delimiters and optional surrounding ASCII whitespace. Inner content must be one JSON object parsed with Python json, with duplicate-key and nonfinite-constant rejection. Exactly point_2d is permitted, containing two finite nonboolean numbers within recorded half-open processed-image bounds. No prose, second object, nested fence, arbitrary number extraction, unexpected field or coordinate repair is accepted. Four valid serialization tests, twenty-one invalid cases, and twelve synthetic coordinate conversions passed. Parser declaration/tests preceded target loading/scoring.

All ten saved responses use one recognized outer JSON fence. Removing that wrapper exposes valid strict point objects. All ten processed dimensions are 672×1484, reconstructed from grid [1,106,48] and patch size14; original dimensions are 1080×2400. Conversion remains x*1080/672, y*2400/1484 with independent axis factors. No coordinate units or ground-truth values changed.

## Results
| Measure | V1 historical | V2 retrospective audit |
|---|---:|---:|
| JSON-valid objects | 0/10 | {metrics['v2_json_valid']}/10 |
| Valid point outputs | 0/10 | {nv}/10 |
| Recovered predictions | — | {metrics['recovered_predictions']} |
| Hit rate among valid outputs | undefined (zero valid) | {hits}/{nv} ({hits/nv:.0%}) |
| Overall contract-scored hit rate | 0/10 | {hits}/10 |

| Task | Human contrast | Processed point | Original pixel point | Hit | Distance (px) |
|---|---|---|---|---|---|
{table}

Point-to-target distance uses the shortest Euclidean distance to the unchanged rectangle (zero inside). Hit uses half-open boxes, matching the previous scorer. Original human rectangles retain fractional pixels from the reviewed percentage geometry. No inferred target corrections or clamping were applied. Raw comparisons, parse decisions and original v1 status are in parser_audit.jsonl and raw_response_comparison.md; per_example_results.csv contains all outcomes. Mean valid-point distance: {metrics['mean_point_to_target_distance_valid_only']:.3f}px.

## Decision
The universal v1 rejection was a serialization failure. After recovery, {n-hits} genuine target misses remain, so serialization alone does not explain the grounding results. These are geometric failures against the human-approved boxes; they do not by themselves establish language-understanding failures. No separate target-description diagnostic was run.

V2 is a separately declared, hash-pinned parser candidate, not a retroactive modification of v1. It merits fresh independent development validation of the unchanged inference prompt plus this adapter, but {hits/nv:.0%} on these ten already-observed examples is not sufficient evidence to release the sealed pilot. Do not tune repeatedly on these examples. Inspect the overlays and remaining misses; investigate a dedicated GUI grounding model if reliability remains inadequate. Constrained decoding is not required to recover these ten outputs, whose inner objects are valid, but may be considered as a separately validated future interface for malformed outputs. No new model was downloaded.

This retrospective, ten-episode development audit establishes neither statistical generalization nor improvement in model localization. Prompt, weights and generated coordinates are unchanged. No full-pilot run or training occurred. No GPU/CUDA use or process signals were needed; Pancancer and holder services were untouched.
'''
(R/'REPORT.md').write_text(report)
for x in original_files:assert sha(OLD/x['path'])==x['sha256']
save('source_unchanged_verification.json',{'files_verified':len(original_files),'all_unchanged':True,'inference_rerun':False,'gpu_initialized':False})
with (ROOT/'PROJECT.md').open('a') as f:f.write(f'\n## {datetime.datetime.now(datetime.timezone.utc).isoformat()} — native output parser v2 audit\n- {R.relative_to(ROOT)}: preserved original inference run; separately declared/tested single-json-fence adapter recovers {nv}/10 outputs. Grounding hits {hits}/{nv}, using unchanged frozen human targets and processed-to-original transform. V1 remains untouched.\n- No inference/GPU use, Label Studio changes, extra models or training. Annotator explanations confirmed evaluator-only via exact prompt reconstruction. Report, per-example comparisons and PNG/SVG overlays saved; full pilot remains gated.\n')
log(json.dumps(metrics))

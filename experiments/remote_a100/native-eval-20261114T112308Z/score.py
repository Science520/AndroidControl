import json,csv,math,hashlib,datetime,textwrap
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image
R=Path(__file__).resolve().parent;ROOT=Path.cwd()
def sha(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def save(n,x):(R/n).write_text(json.dumps(x,indent=2)+'\n')
assert (R/'run.exit').read_text().strip()=='0'
m=json.loads((R/'development_dataset_manifest.json').read_text());assert sha(R/'ground_truth.evaluator_only.jsonl')==m['ground_truth_sha256']
truth={x['example_id']:x for x in map(json.loads,(R/'ground_truth.evaluator_only.jsonl').read_text().splitlines())};inputs={x['example_id']:x for x in map(json.loads,(R/'model_inputs.jsonl').read_text().splitlines())};preds=list(map(json.loads,(R/'predictions.jsonl').read_text().splitlines()));assert len(preds)==len(truth)==10 and {p['example_id'] for p in preds}==set(truth)
(R/'grounding_overlays').mkdir();rows=[]
fig,axes=plt.subplots(2,5,figsize=(15,13),layout='constrained')
for i,p in enumerate(preds):
 t=truth[p['example_id']];x1,y1,x2,y2=t['box'];point=p['parsed']['original_point'] if p['parsed'] else None;valid=point is not None;hit=False;distance=None
 if valid:
  x,y=point;hit=x1<=x<x2 and y1<=y<y2;distance=math.hypot(max(x1-x,0,x-x2),max(y1-y,0,y-y2))
 row={'task_id':t['task_id'],'example_id':p['example_id'],'episode_id':t['episode_id'],'contrast':t['contrast'],'json_valid':p['json_valid'],'coordinate_valid':valid,'hit':hit,'distance_pixels':distance,'predicted_x':point[0] if valid else None,'predicted_y':point[1] if valid else None,'latency_seconds':p['latency_seconds'],'peak_allocated_bytes':p['peak_allocated_bytes'],'raw_response':p['raw_response']};rows.append(row)
 image_path=R/inputs[p['example_id']]['image'];assert sha(image_path)==p['image_sha256'];im=Image.open(image_path)
 def draw(ax):
  ax.imshow(im,extent=(0,im.width,im.height,0));ax.add_patch(Rectangle((x1,y1),x2-x1,y2-y1,fill=False,edgecolor='#00bd70',linewidth=2))
  if valid:
   ax.plot(*point,marker='x',color='#ee0055',markersize=9,markeredgewidth=2)
   nearest=(min(max(point[0],x1),x2),min(max(point[1],y1),y2));ax.plot([point[0],nearest[0]],[point[1],nearest[1]],color='#ee0055',linestyle='--',linewidth=1)
  ax.set_xlim(0,im.width);ax.set_ylim(im.height,0);ax.set_aspect('equal');ax.axis('off');d=f'{distance:.2f}px' if valid else 'invalid';ax.set_title(f'Task {t["task_id"]}: {"INVALID" if not valid else ("HIT" if hit else "MISS")}\nDistance {d}',fontsize=10)
 draw(axes.flat[i]);single,ax=plt.subplots(figsize=(5,11),layout='constrained');draw(ax);single.suptitle(textwrap.fill(inputs[p['example_id']]['instruction'],55),fontsize=10);single.savefig(R/'grounding_overlays'/f'task-{t["task_id"]}.png',dpi=160);single.savefig(R/'grounding_overlays'/f'task-{t["task_id"]}.svg');plt.close(single)
 print('Scored',t['task_id'],'valid',valid,'hit',hit,'distance',distance,flush=True)
fig.suptitle('Native absolute-pixel diagnostic — green: human target; magenta: model point\nTen independently reviewed episodes; original images unchanged',fontsize=14);fig.savefig(R/'grounding_overlays/overview.png',dpi=160);fig.savefig(R/'grounding_overlays/overview.svg');plt.close(fig)
with (R/'per_example_results.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
valid=[x for x in rows if x['coordinate_valid']];hits=sum(x['hit'] for x in rows);n=len(rows)
metrics={'status':'completed','examples':n,'episodes':len({x['episode_id'] for x in rows}),'json_valid_count':sum(x['json_valid'] for x in rows),'json_validity_rate':sum(x['json_valid'] for x in rows)/n,'coordinate_valid_count':len(valid),'coordinate_validity_rate':len(valid)/n,'target_hits':hits,'target_hit_rate':hits/n,'invalid_output_rate':1-len(valid)/n,'mean_distance_pixels_valid_only':sum(x['distance_pixels'] for x in valid)/len(valid) if valid else None,'mean_latency_seconds':sum(x['latency_seconds'] for x in rows)/n,'peak_allocated_bytes':max(x['peak_allocated_bytes'] for x in rows),'full_pilot_ready':False,'manual_prediction_review':'pending user inspection','generalization':'not established: ten examples, selected development sample','per_contrast':{k:{'n':sum(x['contrast']==k for x in rows),'hits':sum(x['contrast']==k and x['hit'] for x in rows)} for k in sorted({x['contrast'] for x in rows})}}
save('metrics.json',metrics)
summary='\n'.join(f'| {x["task_id"]} | {x["contrast"]} | {x["coordinate_valid"]} | {x["hit"]} | {x["distance_pixels"]:.2f} | {x["latency_seconds"]:.2f} |' if x['distance_pixels'] is not None else f'| {x["task_id"]} | {x["contrast"]} | False | False | n/a | {x["latency_seconds"]:.2f} |' for x in rows)
report=f'''# Qwen3B native absolute-pixel development evaluation

Completed {n} generations on {metrics['episodes']} independently reviewed development episodes. **Target hits: {hits}/{n} ({hits/n:.0%}); strict coordinate/contract validity: {len(valid)}/{n}; JSON syntax validity: {metrics['json_valid_count']}/{n}.** Full pilot remains stopped pending manual inspection and a defensible reliability decision.

## Human review preservation
Project 7 tasks 58–67 each have one submitted annotation by reviewer ID 1, with creation/update timestamps; all ten were explicitly approved by the human reviewer. No drafts remained. Each approved annotation contains one finite, unrotated rectangle within the original 1080×2400 image. All instructions, source hashes and served image SHA256 values match the prepared package. Exact exported task/annotation records are preserved under private/; review_validation.json binds IDs, timestamps and hashes. Human decisions and boxes were not changed. Target percentages were converted to original pixels by their declared dimensions. Zero rejected/needs_context submissions were overridden.

## Frozen protocol and leakage controls
Model revision 66285546d2b821cf421d4f5eb2576359d3770cd3; all thirteen files reverified against the pinned receipt before model loading. Native point v1 parser and prompt hashes match the frozen preparation. Each original screenshot and exact current instruction were the only semantic inputs. Prompt dimensions came from processor metadata. Notes, target boxes, contrasts, source actions, goals, trees and other instructions were excluded from model_inputs.jsonl and model chat. The separate scoring process read ground_truth.evaluator_only.jsonl only after inference. No final-pilot labels or predictions were used.

Native AutoProcessor, Transformers 4.51.3/PyTorch 2.6.0+cu124, bf16, SDPA, greedy decoding, 128 maximum new tokens, seed 13. All images processed from 1080×2400 to 672×1484; grid [1,106,48]. Input tensor shapes and rendered prompt hashes were verified per example. The frozen conversion scales x by 1080/672 and y by 2400/1484; no unit guessing, repairs or clamping. Existing CPU evidence records 20 landmark conversions and eleven invalid-output rejections.

## Measured outcomes
| Task | Human contrast | Valid coordinates | Hit | Distance (original pixels) | Generation seconds |
|---|---|---|---|---|---|
{summary}

Mean generation latency: {metrics['mean_latency_seconds']:.3f}s, CUDA-synchronized, excluding preprocessing/load. Peak allocated CUDA memory: {metrics['peak_allocated_bytes']/2**30:.3f} GiB. Per-example reserved/allocated peaks, raw text, grid, prompt and image hashes are in predictions.jsonl. Model load time is recorded separately in execution_receipt.json. Point-to-target distance is Euclidean distance to the closest target boundary (zero inside). Bounds are half-open for hit scoring; invalid results are misses and have undefined distance. This is a one-instruction-per-episode development diagnostic, not the paired 19-group evaluation. No pair metrics or generalization claims are warranted. Contrast coverage is limited to categories present in the human submissions; absent categories were not invented.

## Visual inspection and decision gate

All ten raw responses are Markdown-fenced JSON, rejected by the frozen literal-JSON contract. Thus the 0/10 all-example hit score reflects an output-format failure, not ten measured localization misses. Coordinate accuracy and point-to-target distance are undefined because no output passed parsing. Code fences were not removed and contained numbers were not promoted to predictions. The overlays show unchanged human targets and INVALID labels, with no model point or distance segment.

See grounding_overlays/overview.png and task-specific PNG/SVG overlays. Green rectangles are unchanged human targets; magenta crosses are scaled model points; dashed segments show shortest point-to-target distance. Original screenshots remain separate and hash-verified. Geometric misses alone do not establish an instruction-understanding failure; no target-description condition was run, so identification and localization cannot be separated from these outputs.

Manual human inspection of predictions is still required. This run does not automatically approve the interface. The frozen interface fails the all-output-valid gate and is not recommended for the full pilot. Investigate a dedicated GUI grounding model or separately reviewed structured-output interface, rather than repeatedly tuning this prompt; any changed parser would be a new protocol, not a retrospective success. Do not download additional weights or run the sealed full pilot/training without the next decision.

## Resources
One A100 (GPU0, UUID GPU-85ad0f3d-6017-50ba-720c-e4016c54ae3b) used under the user's exclusive research allocation and specific GPU0 authorization. No scheduler client was found; this records the user-authorized remote allocation, not a fabricated scheduler job. Exclusive local lock and no-existing-context check preceded execution. Persistent tmux ac_eval was used. Pancancer controller/workers retained their PID/start identities. No holder or genuine workload was stopped; restoration was unnecessary. GPU process/memory checks after exit are saved separately. No additional model or training ran.

Attach: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux attach -t ac_eval`.
Log: `tail -f {R.relative_to(ROOT)}/logs/run.log`.
'''
(R/'qwen3b_native_grounding_report.md').write_text(report);(R/'REPORT.md').write_text(report)
with (ROOT/'PROJECT.md').open('a') as f:f.write(f'\n## {datetime.datetime.now(datetime.timezone.utc).isoformat()} — reviewed native grounding evaluation\n- {R.relative_to(ROOT)}: verified all ten Project 7 human approvals, identity/timestamps, rectangles and image/instruction hashes; original annotations unchanged.\n- Frozen native-pixel v1 evaluated on GPU0: {hits}/{n} hits, {len(valid)}/{n} valid coordinates. Raw outputs, latency/memory, independent scorer, overlays and report saved. Full pilot remains gated on reliability/manual inspection; no extra models/training, no Pancancer/holder signals.\n')
print(json.dumps(metrics),flush=True)

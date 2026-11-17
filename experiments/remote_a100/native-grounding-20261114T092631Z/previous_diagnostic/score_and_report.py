from pathlib import Path
import json,csv,math,hashlib,datetime,subprocess
from protocols import original_pixels
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
assert (HERE/'diagnostic.exit').read_text().strip()=='0'
rows=[json.loads(s) for s in (HERE/'predictions.jsonl').read_text().splitlines()]
assert len(rows)==6 and {(r['condition'],r['example_id']) for r in rows}=={(c,'synthetic-development:'+s) for c in 'ABC' for s in ['open','save']}
targets=json.loads((HERE/'preserved/development/grounding.evaluator_only.json').read_text());scored=[]
for r in rows:
    w,h=r['preprocessing']['original_wh'];point,box=original_pixels(r['parsed'],w,h);gt=targets[r['example_id']]
    hit=False;distance=None;iou=None
    if point:
        x,y=point;l,t,rr,b=gt;hit=l<=x<rr and t<=y<b;distance=math.hypot(max(l-x,0,x-rr),max(t-y,0,y-b))
        if box:
            intersection=max(0,min(rr,box[2])-max(l,box[0]))*max(0,min(b,box[3])-max(t,box[1]));union=(rr-l)*(b-t)+(box[2]-box[0])*(box[3]-box[1])-intersection;iou=intersection/union
    scored.append({'condition':r['condition'],'example_id':r['example_id'],'review_scope':'user-confirmed existing OPEN box' if r['example_id'].endswith(':open') else 'synthetic SAVE fixture; no independent human-review receipt','valid':r['parsed']['valid'],'kind':r['parsed']['kind'],'hit':hit,'point_pixels':point,'box_pixels':box,'point_to_target_distance_pixels':distance,'box_iou':iou,'box_iou_ge_0_5':None if iou is None else iou>=.5,'raw_response':r['raw_response'],'target_box':gt,'processed_wh':r['preprocessing']['processed_wh'],'generation_seconds':r['generation_seconds']})
with (HERE/'scored_results.json').open('x') as f:json.dump(scored,f,indent=2)
with (HERE/'per_example_results.csv').open('x') as f:
    writer=csv.DictWriter(f,fieldnames=list(scored[0]));writer.writeheader();writer.writerows(scored)
summary={}
for condition in 'ABC':
    rs=[r for r in scored if r['condition']==condition]
    summary[condition]={'synthetic_instructions':2,'unique_screenshots':1,'user_confirmed_OPEN_hit':rs[0]['hit'],'valid_outputs':sum(r['valid'] for r in rs),'invalid_output_rate':sum(not r['valid'] for r in rs)/2,'descriptive_center_or_point_hits':sum(r['hit'] for r in rs),'abstentions':sum(r['kind']=='abstain' for r in rs)}
with (HERE/'diagnostic_metrics.json').open('x') as f:json.dump({'conditions':summary,'scope':'descriptive fixtures only, not independently reviewed benchmark','independent_screens':1,'bootstrap':'not computed: one screen; two instructions are dependent'},f,indent=2)
# Verify original preservation bytes after GPU work.
for rel,digest in json.loads((HERE/'preservation_manifest.json').read_text()).items():
    with (HERE/rel).open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==digest,rel
image_path=next((HERE/'preserved/development').glob('*.png'))
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
image=Image.open(image_path)
fig,axes=plt.subplots(2,3,figsize=(12,12),layout='constrained')
for r in scored:
    ax=axes[0 if r['example_id'].endswith(':open') else 1,ord(r['condition'])-ord('A')]
    ax.imshow(image,extent=(0,560,840,0));ax.set_xlim(0,560);ax.set_ylim(840,0);ax.set_aspect('equal')
    l,t,rr,b=r['target_box'];ax.add_patch(Rectangle((l,t),rr-l,b-t,fill=False,color='#e69f00',lw=2))
    if r['point_pixels']:
        ax.plot(*r['point_pixels'],'x',color='#d55e00',markersize=8,markeredgewidth=2)
    if r['box_pixels']:
        l,t,rr,b=r['box_pixels'];ax.add_patch(Rectangle((l,t),rr-l,b-t,fill=False,color='#d55e00',lw=1.5,linestyle='--'))
    label='INVALID JSON — not scored' if not r['valid'] else 'hit' if r['hit'] else 'miss'
    ax.set_title(r['condition']+' / '+r['example_id'].split(':')[-1].upper()+' — '+label,fontsize=11)
    ax.set_xlabel('Original x (pixels)');ax.set_ylabel('Original y (pixels)')
fig.suptitle('One synthetic screen, two dependent instructions; orange = target, red = prediction',fontsize=12)
fig.savefig(HERE/'protocol_comparison.png',dpi=160);fig.savefig(HERE/'protocol_comparison.svg');plt.close(fig)
columns='\n'.join(f"| {c} | {v['valid_outputs']}/2 | {v['invalid_output_rate']:.0%} | {'hit' if v['user_confirmed_OPEN_hit'] else 'miss/invalid'} | {v['descriptive_center_or_point_hits']}/2 |" for c,v in summary.items())
detail='\n'.join(f"| {r['condition']} | {r['example_id'].split(':')[-1].upper()} | {str(r['point_pixels']) if r['point_pixels'] else 'N/A (invalid)'} | {'hit' if r['hit'] else 'miss' if r['valid'] else 'invalid'} | {r['point_to_target_distance_pixels'] if r['point_to_target_distance_pixels'] is not None else 'N/A'} | {r['box_iou'] if r['box_iou'] is not None else 'N/A'} |" for r in scored)
raw='\n\n'.join('**'+r['condition']+' / '+r['example_id'].split(':')[-1].upper()+'**\n```text\n'+r['raw_response']+'\n```' for r in rows)
receipt=json.loads((HERE/'execution_receipt.json').read_text())
report=f'''# Qwen 3B grounding diagnostic

Run `{HERE.name}`; model revision `66285546d2b821cf421d4f5eb2576359d3770cd3`. **No tested protocol is validated for the full pilot.** Six generations were completed on the existing single synthetic screen. This is a failure diagnosis, not a benchmark or statistically supported comparison. The 19 final evaluation groups were never used for prompt tuning or inference.

## 1. Original failure and preservation

The previous OPEN response was `{{"state":"click","x":0.49875,"y":0.326388}}`. On 560×840 it maps to (279.3,274.16592). The unchanged OPEN target is [30,150,250,300]. The point is **29.3 pixels right of the target**, on white background (RGB255,255,255), not on SAVE or an adjacent control. Original failed response/logs, image, target file, exact prompt, processor configuration, hashes and adapter are copied under preserved/; hashes verified after the diagnostic. Original run was not overwritten.

![Original image and separate failure overlay](original_failure_overlay.png)

The OPEN button is visually clear and uniquely labeled. Its drawing matches the target, with a minor convention detail: Pillow's rectangle includes the final pixel at x250/y300 while evaluator geometry uses half-open right/bottom edges. This one-pixel difference cannot account for a 29.3px error and was not changed. Prior grid [1,60,40] with patch14 yields processed height840/width560; original size is identical. No crop or resize mismatch explains this failure.

## 2. Official grounding conventions and implementation

The [Qwen release documentation](https://qwenlm.github.io/blog/qwen2.5-vl/) describes both point and box grounding with JSON, trained using actual image-scale coordinates rather than traditional normalization. The [upstream Qwen discussion](https://github.com/QwenLM/Qwen3-VL/issues/830) clarifies that absolute coordinates refer to the resized image. This supports a native absolute-coordinate interface; it does not establish reliable direct [0,1] output on this 3B checkpoint. Normalized instruction-following is not prohibited, but must be validated empirically.

Installed Transformers4.51.3 code was inspected and copied with hashes: inspected_image_processing_qwen2_vl.py and inspected_modeling_qwen2_5_vl.py. smart_resize rounds dimensions to patch_size×merge_size=28 multiples within min/max pixel bounds, preserving aspect ratio approximately; this image remains560×840. image_grid_thw stores temporal/height/width patch counts; multiply spatial counts by patch_size14 to recover processed dimensions. The installed image preprocessing path resizes/rescales/normalizes and patches; no crop is applied here. Conditional generation emits coordinate strings through lm_head; there is no deterministic geometric guarantee on those text tokens.

For an explicitly declared native absolute-pixel protocol, transform `x_original=x_processed×W_original/W_processed` and likewise for y. Do not apply this transformation to outputs requested as normalized. The conversion unit test passed on differing original/processed sizes. Native absolute generation was **not** run in this comparison, and the old failed response was not reinterpreted. See [version-specific implementation documentation](https://huggingface.co/docs/transformers/v4.51.3/en/model_doc/qwen2_5_vl) and official_findings.json.

## 3. Frozen diagnostic conditions

A reuses the exact previous direct normalized point prompt. B asks for a normalized [left,top,right,bottom] target box. C asks for a short visible target description and normalized point in the same response. Each has its own prompt/hash in frozen_diagnostic_config.json. The coordinate convention in **all three tested conditions is [0,1] relative to full image width/height**, per requested schemas. B center hit and box IoU are distinct diagnostic measures; a box is never silently substituted for the pilot click output. All examples and conditions were fixed before generation; none were selected based on predictions. One fresh message per instruction/condition; no conversational carryover or ground-truth input.

Strict parsing rejects trailing punctuation, duplicate keys, unsupported fields, malformed escaping, nonfinite/Boolean/out-of-range coordinates and degenerate/reversed boxes. No output was trimmed, repaired, clamped or reinterpreted. Sixteen parser/conversion tests passed. Model and processor match the previous environment, BF16/SDPA, greedy128-token limit, seed13, native processor min/max pixels200704/1003520. All six visual tensors have image_grid [1,60,40], pixel_values[2400,1176], processed560×840. Actual text shapes, prompts and latencies are recorded per response.

## 4. Development results and limitations

Available data: **one synthetic screen**, two dependent instructions. The user explicitly confirmed OPEN's target in the task. SAVE is a pre-existing generated fixture without an independent human-review receipt. No separate set of approximately10 independently reviewed examples was found; additional development annotations were requested. Do not call the two instructions independent samples or calculate a bootstrap interval from them.

| Protocol | Valid outputs | Invalid rate (2 fixtures) | User-confirmed OPEN | Descriptive point/center hits (2 fixtures) |
|---|---:|---:|---|---:|
{columns}

| Protocol | Target | Original-pixel point / box center | Outcome | Distance to target (px) | Box IoU |
|---|---|---|---|---:|---:|
{detail}

Distances are Euclidean point-to-rectangle distances, zero inside; invalid outputs have no spatial score rather than repaired coordinates. B/SAVE center hits, but IoU is0.4704, below a descriptive0.5 threshold: a center hit does not mean tight full-button localization. Outcomes from this single screen do not establish comparative reliability.

![Three protocol diagnostic comparison](protocol_comparison.png)

## 5. Error analysis

A/OPEN exactly reproduces the prior failure. A/SAVE also misses: its point is below-left of the SAVE button, on whitespace. No resize/crop discrepancy explains either. B/OPEN appends a period after its JSON object and is invalid. C outputs add trailing periods and malformed escaped label quotes, so both are invalid. Human inspection of raw C text sees descriptions naming the visible blue OPEN and green SAVE buttons, but these words can also echo the instruction. They are not proof of correct visual identification, and no numeric localization score is extracted from invalid responses. Target identification, serialization and location prediction remain separate possible failure stages. None of these errors proves a language-understanding failure.

Raw outputs, unmodified:

{raw}

## 6. Recommended interface and decision

**Do not promote A, B or C to a validated frozen pilot interface.** Their prompt hashes are frozen for reproducibility of this diagnostic only. B's single SAVE center hit is insufficient to select it, especially with OPEN invalid and IoU below0.5. C did not solve strict serialization. No normalized-protocol improvement is established.

The evidence-supported next candidate is native absolute point output such as a single `{{"point_2d":[x,y]}}` in processed-image pixels, with strict bounds and deterministic processed-to-original conversion. This is a proposed new predeclared condition, **not an executed or validated adapter**. Keep its prompt/parser fixed before testing approximately10 separately reviewed development examples from diverse screens/episodes and target types; do not tune on final pilot groups. Such validation must include original-versus-processed dimensions and absence of target metadata in model input. If strict JSON remains unreliable, evaluate a separately declared serialization protocol rather than silently repairing responses.

Qwen3B is operationally capable of loading/generation, but **not yet ready for the full19-group evaluation under a defensible frozen grounding protocol**. No full pilot, training or other model download occurred.

## 7. Resource preservation and artifacts

GPU0 was rechecked empty and used under the user's diagnostic authorization. GPU2 was also inspected, but not used. Restored pancancer controller and worker PID/start-time identities remained unchanged before/after. No signals, job restart, holder pause or holder restoration occurred. The model process exited; final NVML process listing contains only the genuine jobs on GPUs1/3. GPU0 memory returned to0MiB; transient utilization in the exit sample may reflect the just-finished kernel window.

Load time {receipt['load_seconds']:.3f}s; peak allocated {receipt['peak_allocated_bytes']:,} bytes; exact per-response latency is in predictions.jsonl. Execution ran in ac_eval with logs/diagnostic.log and diagnostic.exit=0. Exit0 means the diagnostic completed, not that model grounding passed. Preservation/report/figure/source hashes are in artifact_manifest.json.

Attach: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux attach -t ac_eval`. Log: `tail -n80 {HERE}/logs/diagnostic.log`.
'''
with (HERE/'qwen3b_grounding_diagnostic.md').open('x') as f:f.write(report)
with (ROOT/'PROJECT.md').open('a') as f:f.write('\n## '+datetime.datetime.now(datetime.timezone.utc).isoformat()+' — Qwen A/B/C grounding diagnostic completed\n- '+str(HERE.relative_to(ROOT))+': six generations on one existing synthetic screen only; no final evaluation data used. A0/2 hits, B1/2 center hits with OPEN invalid, C0/2 valid outputs. These dependent fixtures are not a benchmark. Sixteen parsing/conversion tests passed; original miss reproduced, no resize/crop mismatch.\n- Official sources support native absolute processed-image coordinates; proposed native point condition remains untested. No validated production protocol selected; independent reviewed development examples requested. GPU0 released; genuine job identities unchanged; no holder signals, new models or training. Report and scientific overlays saved.\n')
print(json.dumps(summary,indent=2));print('Diagnostic report written; inspect figures before final artifact seal',flush=True)

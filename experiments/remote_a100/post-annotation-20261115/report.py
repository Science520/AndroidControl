import datetime,hashlib,json,math,os
from collections import Counter
from pathlib import Path
O=Path(__file__).resolve().parent;ROOT=O.parents[2];P=O.parent/'prospective-grounding-20261114T153500Z'
def log(x):print(datetime.datetime.now(datetime.timezone.utc).isoformat(),x,flush=True)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(n,v):(O/n).write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
log('Stage 1: independent field-by-field diagnostics, without repairing submitted values')
tasks=json.loads((O/'checkpoint/submitted_tasks.json').read_text());manifest=json.loads((P/'candidate_manifest.json').read_text());expected={e['example_id']:e for e in manifest['examples']};rows=[];reviewers=set();created=[];updated=[];visual_count=0;bad_geometry=[]
for t in tasks:
 e=expected[t['data']['example_id']];anns=[]
 for a in t['annotations']:
  who=a['completed_by'];reviewers.add(who['id'] if isinstance(who,dict) else who);created.append(a['created_at']);updated.append(a['updated_at'])
  choices={r['from_name']:r['value']['choices'] for r in a['result'] if 'choices' in r.get('value',{})};boxes=[];issues=[]
  for r in a['result']:
   if r.get('type')!='rectanglelabels':continue
   v=r['value'];w,h=e['original_size'];box=[v['x']*w/100,v['y']*h/100,(v['x']+v['width'])*w/100,(v['y']+v['height'])*h/100]
   ok=all(type(x) in (int,float) and math.isfinite(x) for x in box) and 0<=box[0]<box[2]<=w and 0<=box[1]<box[3]<=h and r['original_width']==w and r['original_height']==h and v.get('rotation',0)==0 and r.get('image_rotation',0)==0
   if not ok:issues.append('invalid geometry');bad_geometry.append(a['id'])
   if v['rectanglelabels']==['visual_target_region']:visual_count+=1
   boxes.append({'label':v['rectanglelabels'],'box':box,'geometry_valid':ok})
  greens=[b for b in boxes if b['label']==['verified_action_region']]
  if choices.get('functional_coverage') in [['partial'],['complete']] and not greens:issues.append('functional coverage claims verified regions but none supplied')
  anns.append({'annotation_id':a['id'],'choices':choices,'boxes':boxes,'issues':issues,'notes':[r['value']['text'] for r in a['result'] if r['from_name']=='notes']})
 rows.append({'task_id':t['id'],'example_id':e['example_id'],'episode_id':e['episode_id'],'application_package':e['application_package'],'instruction':e['instruction'],'annotations':anns,'draft_count':len(t.get('drafts',[]))})
save('field_diagnostics.json',rows)
assert len(tasks)==20 and sum(len(t['annotations']) for t in tasks)==21 and visual_count==21 and not bad_geometry
assert reviewers=={1}
# Per-task categories agree across the two Task 68 submissions; no authoritative selection implied.
contrasts=Counter()
for r in rows:
 values={tuple(a['choices']['contrast']) for a in r['annotations']};assert len(values)==1;contrasts[next(iter(values))[0]]+=1
episodes=Counter(r['episode_id'] for r in rows);apps=Counter(r['application_package'] for r in rows)
save('field_summary.json',{'tasks':20,'submissions':21,'reviewer_ids':sorted(reviewers),'first_created_at':min(created),'last_updated_at':max(updated),'visual_rectangles':visual_count,'invalid_geometry':0,'verified_action_regions':0,'supplied_interaction_evidence':0,'episodes':dict(episodes),'applications':dict(apps),'human_contrast_per_task':dict(contrasts),'unique_image_hashes':len({expected[t['data']['example_id']]['image_sha256'] for t in tasks}),'eligible_under_frozen_schema':0,'semantic_spot_checks':[68,76,82,84]})
checkpoint=json.loads((O/'checkpoint/checkpoint_manifest.json').read_text())['checkpoint_id']
table='| Task | Submitted annotation(s) | Drafts | Human contrast | Required resolution |\n|---|---|---:|---|---|\n'
for r in rows:
 issues='Change partial to not_assessed if no interaction evidence; resubmit'
 if r['task_id']==68:issues+='; explicitly resolve submissions 57/58 and draft without deleting historical evidence'
 if r['task_id']==76:issues+='; review search-bar versus search-icon instruction mismatch'
 table+=f'| [{r["task_id"]}](http://127.0.0.1:8081/projects/8/data?task={r["task_id"]}) | '+', '.join(str(a['annotation_id']) for a in r['annotations'])+f' | {r["draft_count"]} | {r["annotations"][0]["choices"]["contrast"][0]} | {issues} |\n'
qa=f'''# Annotation QA — HOLD at Phase 1

## Observed results

Project 8 has **20/20 tasks with submissions**, but **21 submitted annotation objects**: Task 68 has annotations 57 and 58 plus one draft. Reviewer ID 1 (`annotator@localhost.local`) matches the retained local reviewer directory; native creation/update timestamps are saved unchanged. Earliest creation: {min(created)}; latest update: {max(updated)}. This verifies account provenance, not a second independent human adjudicator or an external identity attestation.

All 20 original screenshots served by Label Studio match the frozen hashes; exact instruction strings and their UTF-8 hashes match. All 21 blue rectangles have finite positive extents, correct 1080×2400 original dimensions, zero rotation and in-bounds coordinates. No boxes were rounded, clamped, expanded or replaced. There are 20 distinct image hashes and 20 canonical exact-image duplicate clusters. Repeated episodes are expected by the preregistration, not automatically disqualifying: 9 episodes with 1–3 examples each. Nine application packages remain represented. Human contrasts per task are object=17, attribute=3; duplicate Task 68 annotations agree on object. These descriptive coverage counts would meet the numerical coverage minima if submissions were otherwise valid; they do not make the current export eligible.

**Every one of the 21 submissions selects functional_coverage=partial, but there are zero green verified_action_region rectangles and zero interaction-evidence records.** The reviewer notes repeatedly state that behavior has not been independently tested. The frozen schema defines partial as a nonempty independently verified subset of action regions; it does not mean partial confidence in screenshot-based target identity. Therefore no submission is valid under the frozen schema. Not_testable and visually_identified are compatible, but neither makes an empty functional subset verified. No missing evidence is counted as success.

## Required human resolution

{table}

For screenshot-only review, retain the intended blue box and visual decision, select visually_identified + not_testable, and set functional_coverage=not_assessed. Leave green regions empty. This is a proposed correction, not an automatic metadata rewrite or approval. All current submissions, draft contents and the database are already preserved in the new checkpoint/backup.

Task 68 cannot be resolved by silently choosing the latest record. The user must identify the authoritative submission and resolve the draft. Because history must be preserved, an explicit versioned human reconciliation record may be needed if both native submissions must remain; the current validator intentionally rejects multiple submitted annotations. Do not delete historical records just to satisfy a validator. Any reconciliation adapter must be documented/tested as a new annotation protocol version before inference; scoring thresholds stay unchanged.

## Instruction and visual-identity audit

Direct original-image spot checks were performed for 68, 76, 82 and 84, in addition to geometry/source checks for all 20. Task 68's Where2Go navigation item visibly supports the stylized wording, but its two boxes still need an authoritative human choice. Task 82's standalone plus floating action button is distinguishable from the smaller compound symbol in the Water card. Task 84 has both an app search icon and keyboard search key; the note explicitly selects the app control, which is a coherent interpretation, not a verified interaction outcome.

**Task 76 warrants explicit human resolution:** its exact instruction says “click on the search bar”; the screenshot shows a top-toolbar magnifying-glass icon and no search field. The submitted note explicitly substitutes this search entry point. That is an interpretation of a mismatched instruction, not proof of an unambiguous literal target. Recommend needs_context/rejected unless an independently documented pre-prediction review resolves that interpretation; do not rewrite the instruction or move the box automatically. This QA does not claim an exhaustive semantic approval of all other screenshots. Full semantic eligibility remains pending alongside the failed structural gate.

No near-duplicate-family equivalence is established beyond canonical exact-image clusters. Existing source hashes and exclusions against all pilot/prior-development episodes and their clusters remain frozen. No sealed labels were read for this QA. Tasks 58 and 62 retain unresolved exact-point/label outcomes; no new independent interaction evidence was supplied.

## Immutable checkpoint and execution

Checkpoint ID: `{checkpoint}`. Location: `checkpoint/`, with full native tasks, project, reviewer directory, normalized-valid records (empty), validation details and a SHA256 manifest. Files are read-only, directory owner-only. This is an immutable **submitted-data snapshot**, not an approved inference dataset. A future corrected review must create a new checkpoint; do not overwrite this one.

All five database-content fingerprints (projects, tasks, annotations, drafts, predictions) are unchanged by QA. Original protocol, amendment and 425 historical file hashes verified. No inference, GPU query/allocation, holder change, Pancancer signal, new model download or training occurred. QA ran in server-side tmux ac_postannotation and completed with exit 0; exit 0 means audit completion, not annotation acceptance. The job has finished; no hidden automatic GPU continuation is running. Laptop disconnection cannot resolve the required human choices.
'''
(O/'annotation_qa_report.md').write_text(qa)
log('Stage 2: write explicit blocked-stage reports; no invented evaluation results')
(O/'development_grounding_report.md').write_text('''# Development grounding — NOT RUN

Observed: Phase 1 failed the previously frozen annotation/evidence gate. All 20 tasks have submissions, but partial functional coverage lacks verified regions on every submission; Task 68 additionally has two annotations and a draft. See annotation_qa_report.md. No eligible inference dataset was released from the new snapshot.

Evaluated examples: **0**. Raw generations, parsed coordinates, hit/miss, point-to-box distances, latency, peak GPU memory, invalid-output rate and confidence intervals: **N/A**, not zero. No prediction overlays exist because no prediction was generated. Original screenshots remain unchanged. Historical 7/10 is not a result for this new batch.

The frozen V2 candidate remains Qwen2.5-VL-3B-Instruct revision 66285546d2b821cf421d4f5eb2576359d3770cd3, absolute processed-pixel points and independent-axis conversion. The original prompt/parser/processor configuration and weight hashes are copied under frozen/. No model load or weight rehash occurred because the preceding gate failed; a future run must reverify weights and GPU allocation before loading.

After human reconciliation: create a new checkpoint; complete visual-identity QA; verify coverage; freeze code/inputs/statistics before predictions; run one original screenshot plus one exact instruction independently. Evaluator-only boxes/notes/actions/trees must be absent from model input and inference-module imports. Record all raw responses, including invalid ones, and use the unchanged parser without repair. Score only afterward in a separate evaluator process. Report episode-macro and item-weighted metrics plus 10,000 episode bootstrap draws with seed 20261114; item Wilson intervals are descriptive only. Repeated states in one episode are not independent samples.

No GPU was allocated or polled. User authorization for development inference is recorded, but it cannot override the explicitly requested prerequisite gate or justify interrupting Pancancer. Future long-running validation must run under tmux with stage logs/exit receipts. No automatic retries, threshold changes or old-ten reruns.
''')
freeze=json.loads((P/'freeze_receipt.json').read_text())
save('protocol_hold_manifest.json',{'status':'HOLD_NOT_RELEASED','reason':'annotation QA failed before inference','model_revision':freeze['model_revision'],'model_weight_hashes':freeze['model_weight_hashes'],'prompt_sha256':freeze['prompt_sha256'],'parser_sha256':freeze['parser_v2_sha256'],'processor_sha256':freeze['processor_sha256'],'coordinate_conversion':freeze['conversion'],'protocol_sha256':sha(O/'frozen/prospective_grounding_protocol.md'),'annotation_amendment_sha256':sha(O/'frozen/annotation_form_amendment.md'),'checkpoint_id':checkpoint,'predictions':0,'release_approved':False})
(O/'prospective_protocol_release.md').write_text('''# Prospective protocol release — HOLD / NOT RELEASED

Observed: annotation QA failed before any new predictions. This is not a Qwen accuracy failure: the model was not evaluated. protocol_hold_manifest.json pins the exact copied protocol, amendment, prompt, V2 parser, processor configuration, model revision and recorded weight hashes. No release manifest asserting success is issued.

Unchanged preregistered gates: at least 18 valid approvals, 8 episodes, 7 packages, no episode above 3 examples, at least two human contrast categories with at least two examples each; no unresolved visual identity or provenance violations; strict output validity 100%; exact visual-target hit rate >=85%; episode-macro exact accuracy >=80%. Functional scoring separately requires >=10 complete verified-region examples across >=5 episodes, >=90% verified functional-region hits and 100% validity. Zero supplied functional evidence means functional results N/A, never success.

Output validity remains the exact frozen V2 schema/fence/range contract. Coordinates remain continuous original-image pixels after independent x/y scaling, scored with half-open rectangles and no dilation/clamping. Partial functional regions supply supported hits and unknown outside outcomes; complete-region hit rate is distinct from executed action success. Invalid responses count as misses in fixed eligible denominators. None of these rules changes because of the current annotation problems.

The UI v1.1 amendment is already frozen and does not relax functional-evidence semantics. If the user authorizes explicit multiple-submission reconciliation, record a new annotation adapter version with source IDs/hashes and human selection; preserve all originals. Do not silently pick the latest Task 68 record or change partial to not_assessed.

Even after a later successful development validation, STOP for explicit user release approval before touching the sealed pilot. No new model comparisons or training are authorized by a statistical pass alone.
''')
(O/'sealed_pilot_evaluation.md').write_text('''# Sealed pilot evaluation — BLOCKED / NOT RUN

Observed: no pilot inference or target-label inspection was performed in this stage. Development QA has not passed and explicit pilot release approval has not been supplied. No pilot metrics exist for this run; report all as N/A.

Historical expected checkpoint: 6d37189251d73eaa51bd217f6f803b0a7525dfc0a2f108c7bddae7fa9dda36bb; 19 approved groups, 76 instructions, 15 episodes, Task 2 rejected. These are prior recorded expectations, **not a fresh revalidation**. Actual checkpoint contents and hashes must be revalidated only after release approval, before inference.

Deferred evaluation plan (not executed): use one screenshot and one instruction per call; keep all four variants grouped for splits. Reuse audited metric semantics in experiments/pilot_20/protocol.py: Target Hit Rate averages intended hits; Pair Joint Accuracy requires all four variants correct; Intent Switch Accuracy averages joint correctness of (A1,B1) and (A2,B2); Paraphrase Consistency averages joint correctness for (A1,A2) and (B1,B2). These consistency metrics require correct targets, not merely identical wrong coordinates. Invalid Action Rate counts invalid outputs; per-contrast results and episode-cluster bootstrap intervals accompany pooled results. Freeze exact implementation before predictions, retain invalid outputs, and never tune model/prompt on this sealed set.

Functional annotations must not be invented from existing pilot visual boxes. No historical targets/checkpoints/reports were modified. The pilot remains sealed.
''')
(O/'multi_model_comparison.md').write_text('''# Multi-model comparison — DEFERRED

Observed: no additional model was downloaded, loaded, trained or evaluated. Qwen3B development evaluation has not started because annotation QA failed. Comparative scores are N/A.

Requested future conditions: Qwen2.5-VL-7B, SmolVLM2-2.2B, UI-TARS-1.5-7B. These are named conditions only; exact repositories, revisions, compatibility, licenses, processor interfaces and current storage requirements have not been newly verified here. Do not assume a shared point format, coordinate scale or native prompt.

Only after Qwen3B evaluation is complete and reviewed: verify quota/capacity and existing storage policy, pin revisions and all weight/processor/tokenizer hashes, audit each native interface on separate nonpilot development data, preregister parser/transforms and model-specific prompts before generations, match decoding budgets where defensible and report any non-equivalence. Match evaluated examples and report paired episode-level uncertainty. Log compute, invalid formats, latency and memory without interpreting interface failures as semantic failures. Freeze each condition before any authorized sealed evaluation; no model-specific pilot tuning.

No download estimates or readiness claims are fabricated. This document records a blocked downstream stage, not permission to start transfers.
''')
(O/'relational_selection_research_design.md').write_text('''# Relational selection research — conditional design, not an executed experiment

## Observed foundation and current gate

Current development QA is blocked; there are no new Qwen results and no new training results. The historical sealed pilot is 19 groups/15 episodes, far too limited to establish the proposed training effect. Phase 7 execution is deferred until preceding gates pass. The following is a design proposal requested for review; no pool expansion, selector training or experimental comparison was launched.

The scientific hypothesis is that decision-relevant relationships among examples improve language-conditioned action learning under fixed budgets. This is untested. Distinguish gains caused by relation coverage from gains due to more screenshots, tokens, favorable labels or repetitions.

## Proposed pool and splits

Aim initially for 200–400 valid groups, conditional on available independent episodes, human QA and prospective power analysis; this is a collection target, not an achieved dataset or guaranteed adequate sample size. Track images, groups, episodes, applications, contrast relations, target visibility and action evidence independently. Collect all variants before applying selectors. Partition connected components of episode identity and duplicate-family links before selection; keep each group's four evaluation variants together. Never add the sealed pilot to development/training or mine its outcomes for selection features. Use a distinct selector-development set, training pool and untouched evaluation set.

Before committing collection size, preregister a smallest practically relevant change in relational metrics, an acceptable uncertainty width, primary comparisons, multiplicity control and desired power. Estimate episode-level outcome variance/correlation using an independent feasibility set, then simulate paired selector comparisons under plausible effect/correlation ranges. State assumptions and sensitivity; do not claim 200–400 groups is powered without this analysis. Independent episodes, not the raw number of paraphrases, determine useful replication.

## Selector arms to preregister

| Arm | Proposed selection information | Confound to control |
|---|---|---|
| Random | Random feasible selection under the same constraints | Same candidate eligibility and compute budget |
| Quality | Predeclared prediction-independent human/source QA scores | Annotation effort and label leakage |
| Difficulty | Frozen reference model scores on training-pool examples only | Do not exploit test/pilot outcomes; account for scoring compute |
| Embedding diversity | Frozen encoder/representation, normalization and diversity criterion | No test-dependent encoder tuning; equal per-image constraints |
| Weasel | Pending exact paper/repository/version specification | Name alone does not define an implementable reproducible baseline |
| Pair-preserving | Retain specified intent or paraphrase relations as a selection unit | Pair type and cardinality fixed in advance |
| Relational utility | Proposed score for useful contrast coverage and complementary examples, penalizing redundancy | Formula, weights and any training fixed using selector-development data only |

Weasel is intentionally unresolved: identify the intended source/implementation before defining this arm. Do not relabel another algorithm as Weasel or fabricate a reference. For the proposed method, separately ablate relation information, ordinary quality weighting and diversity penalties so any observed effect can be attributed more narrowly.

## Exact-budget feasibility and a new candidate-pool design

The current four-variant design has a real limitation, already encoded in experiments/pilot_20/learning.py: if a selected screenshot contributes all four unique variants and all arms must have the same per-screenshot exposure, every arm is forced to use the same four variants on those images. That leaves no nontrivial example-selection contrast. Repeating unrelated examples or reporting only matched total image counts does not solve per-image exposure mismatch.

Propose a new overcomplete pool per screenshot: more than four independently validated instructions, multiple intent contrasts and multiple legitimate paraphrases per intent, with clear relation labels. Preassign the same screenshot multiset and exposure quota k to every arm, where k is smaller than the eligible instruction count for each screenshot. Every selector then chooses different instruction subsets under identical image quotas. Evaluate on held-out episodes with independently authored relational quartets. This tests within-screenshot relational selection; it does not claim an effect of choosing different images. A separate image-selection experiment would change the estimand and require separately declared exposure controls.

Measure actual nonpadding training tokens using the pinned tokenizer/processor, including image tokens and all instruction/response tokens. Use a feasibility solver before training to enforce equal per-image occurrence counts, total nonpadding tokens, optimizer steps, update schedule and loss-token accounting across arms. Do not count padding as equal information or truncate semantics merely to reach a token budget. Overcomplete text alternatives may help feasibility but do not guarantee exact equality. If no feasible solution exists, expand the pool or redesign the quotas and preregister the new design; do not silently relax constraints or report a matched comparison. Restrict all selectors, including random, to the same feasible domain and report the resulting estimand.

## Training and analysis proposal

Use identical initial model/adapter hashes, architecture, optimizer, learning rate schedule, precision, batching and cumulative update schedule across arms. Save selected IDs and full exposure/token ledgers before training. Use matched seeds across arms; initially plan at least three seeds, then choose the final number using the prospective power/variance analysis. Do not treat repeated seeds as independent test episodes. Log per-epoch progress and resumable checkpoints in tmux; never reclaim Pancancer GPUs by killing or suspending jobs.

Primary outcome should be a preregistered relational metric such as group joint correctness or intent-switch joint correctness; retain target hit rate and invalid-action rate as secondary safeguards. Compare paired arm differences on the same held-out episode components; bootstrap at episode level and separately report variation across training seeds, applications and contrasts. Preregister multiplicity treatment for the many baseline comparisons and present effect sizes with uncertainty, not only rankings. Distinguish visual-box scores from independently verified functional-region scores. No strong claim of improved learning is justified until matching constraints, dataset independence, sufficient episode coverage and uncertainty checks all pass.

All statements in this design section are recommendations/hypotheses. No selector performance, power, expanded dataset size or training improvement has been observed in this run.
''')
(O/'README.md').write_text('''# Post-annotation pipeline — stopped at human QA gate

Project: http://127.0.0.1:8081/projects/8/data/

Start with [annotation_qa_report.md](annotation_qa_report.md). All 20 tasks are submitted, but functional_coverage=partial conflicts with zero verified action regions/evidence. Task 68 additionally has two submissions and a draft. Task 76 has a search-bar/search-icon interpretation issue. Preserve existing records; obtain explicit human corrections/reconciliation before a new checkpoint.

Reports:
- [Annotation QA](annotation_qa_report.md)
- [Development grounding: not run](development_grounding_report.md)
- [Prospective release: hold](prospective_protocol_release.md)
- [Sealed pilot: blocked](sealed_pilot_evaluation.md)
- [Multi-model comparison: deferred](multi_model_comparison.md)
- [Relational selection: conditional research design](relational_selection_research_design.md)

QA and report generation ran in remote tmux and persist as logs/checkpoints on the server. Both jobs finish when their current work is complete; no inference is scheduled to bypass the failed gate. No GPU/Pancancer changes occurred. Read-only checkpoint and private SQLite backup preserve the native human evidence. Later corrections require a new timestamped checkpoint, not overwriting this one.
''')
log('Stage 3: verify preservation and seal report artifacts')
for p,h in json.loads((O/'preservation_before.json').read_text())['historical'].items():assert sha(ROOT/p)==h
for f in json.loads((O/'checkpoint/checkpoint_manifest.json').read_text())['files']:assert sha(O/'checkpoint'/f['path'])==f['sha256']
with (ROOT/'PROJECT.md').open('a') as f:f.write('\n## '+datetime.datetime.now(datetime.timezone.utc).isoformat()+' — post-annotation pipeline blocked by human QA\n- **Completed:** Exported Project 8 in tmux and sealed checkpoint '+checkpoint+'. 20 submitted tasks/21 annotations, 21 valid blue rectangles, exact images/instructions verified.\n- **Gate:** All submissions select partial functional coverage without any verified action region/evidence; Task 68 has annotations 57/58 plus a draft. Task 76 search-bar versus search-icon wording flagged. No automatic corrections or approvals.\n- **Files:** experiments/remote_a100/post-annotation-20261115/ contains six requested reports, field diagnostics, protocol hold manifest, private backup and immutable checkpoint.\n- **State:** Development inference, sealed pilot, model comparison and training not run. Historical hashes and database content unchanged; no GPU/Pancancer/holder actions. Await human reconciliation, then a new checkpoint.\n')
save('pipeline_status.json',{'phase':1,'status':'blocked_on_human_annotation_resolution','checkpoint_id':checkpoint,'reports_complete':6,'development_predictions':0,'sealed_pilot_run':False,'additional_models_downloaded':False,'training_started':False,'background_inference_scheduled':False,'user_action_required':True})
files=[{'path':str(p.relative_to(O)),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(O.rglob('*')) if p.is_file() and p.name not in ['artifact_manifest.json','report.log','report.exit']]
save('artifact_manifest.json',{'files':files,'excluded':['artifact_manifest.json','report.log (active)','report.exit (written by launcher after exit)']})
log('Complete: six reports sealed; human QA gate remains closed, no inference')

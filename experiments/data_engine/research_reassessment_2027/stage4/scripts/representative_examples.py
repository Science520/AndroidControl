"""Readable evaluator examples; kept separate from blind review/model inputs."""
import json,pathlib
H=pathlib.Path(__file__).resolve().parents[1]
rows=[json.loads(l) for l in (H/'data/representative_examples.jsonl').read_text().splitlines()]
chosen=['remove_step_instruction','marker_history','goal_append_instruction','wrong_step_instruction_argument','wrong_goal_argument','wrong_history_last_action','format_reordered']
parts=['# Representative evaluator examples\n\nThese are source-backed transformations, not human-verified semantic conflicts. Original images are unchanged. The complete machine-readable examples retain all original fields and provenance.\n']
for kind in chosen:
    found=[r for r in rows if r['transformation_type']==kind]
    if not found:continue
    r=found[0];parts.append(f"## {kind}\n\nSource `{r['original_record_id']}`; dataset `{r['dataset_id']}`; split `{r['split']}`. [Original screenshot](../../../../{r['screenshot']}).\n\n```json\n"+json.dumps({'original_context':r['original_context'],'transformed_context':r['context'],'source_action_reference':r['ground_truth_action'],'parameters':r['transformation_parameters'],'expected_decision':r['expected_decision'],'validation_status':r['validation_status']},ensure_ascii=False,indent=2)+'\n```\n')
parts.append('## Near-miss candidate, not an accepted conflict\n\n`ac:1426:10`: the goal specifies an event at 1 p.m.; the screenshot shows a time dialog with PM selected and visible AM/PM/OK controls. The existing “select PM” alternative need not violate the task. “Select AM” is a separate review candidate based on direct visual inspection, without an invented box, coordinate or element ID. Execution and fallback sufficiency remain independently unverified. See human_review/tasks.json; this candidate is not included as a verified semantic-conflict training record.\n')
(H/'representative_examples.md').write_text('\n'.join(parts))
print(f'Wrote {len(parts)-2} representative transformation examples and one pending visual candidate.',flush=True)

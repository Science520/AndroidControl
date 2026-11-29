"""Supplemental source checks, blind review payload and explicit pilot annotations."""
import ast,collections,copy,hashlib,json,logging,math,pathlib
HERE=pathlib.Path(__file__).resolve().parents[1];ROOT=HERE.parents[3];RR=HERE.parent
logging.basicConfig(level=logging.INFO,format='%(asctime)s %(message)s')
load=lambda p:[json.loads(l) for l in p.read_text().splitlines() if l.strip()]
def dump(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def main():
    logging.info('[1/4] Independently verify AndroidControl targets and source-prefix histories')
    ac=load(ROOT/'experiments/data_engine/v2/A/records.jsonl');by={r['source_id']:r for r in ac};ep=collections.defaultdict(list)
    assert all(r['split'] in ('train','validation') for r in ac)
    for r in ac:ep[r['episode_id']].append(r)
    for rows in ep.values():rows.sort(key=lambda r:r['step_id'])
    tree=ast.parse((RR/'lora/build_data.py').read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='target');ns={};exec(compile(ast.Module(body=[fn],type_ignores=[]),'existing_ac_converter','exec'),ns)
    originals=load(HERE/'data/originals.jsonl')
    checked=0
    for p in [RR/'lora/data'/n for n in ['train_subset.jsonl','eval_validation.jsonl','eval_probe_labelled.jsonl']]:
        for r in load(p):
            assert r['target']==ns['target'](by[r['source_id']]);prev=[x for x in ep[r['episode_id']] if x['step_id']<r['step_id']][-3:]
            assert r['history']==[ns['target'](x) for x in prev];checked+=1
    go=load(ROOT/'experiments/data_engine/second_dataset/gui_odyssey/common/records_eligible.jsonl')
    invalid=[];sizes=collections.Counter();missing=collections.Counter()
    for r in go:
        t=r['target'];kind=t['action']
        if kind in ('click','long_press') and not all(isinstance(t[k],(float,int)) and math.isfinite(t[k]) and 0<=t[k]<=1 for k in ['x','y']):invalid.append(r['source_id'])
        if kind=='scroll' and t['direction'] not in ['up','down','left','right']:invalid.append(r['source_id'])
        for f in ['apps','sam2_bbox','device_name','goal','step_instruction']:missing[f]+=not bool(r[f])
    image=load(HERE/'audit/image_cache.jsonl');ic={r['path']:r for r in image};mismatch=0;go_checked=0
    for r in go:
        if r['screenshot'] in ic:
            c=ic[r['screenshot']];mismatch+=(c['width'],c['height'])!=(r['device_w'],r['device_h']);go_checked+=1
    dump(HERE/'audit/supplemental_source_checks.json',{'ac_targets_and_histories_verified':checked,'go_invalid_action_source_ids':invalid,'go_missing_fields':dict(missing),'go_audited_image_rows':go_checked,'go_image_device_size_mismatch':mismatch,'near_duplicate_threshold':'256-bit repository dHash <=2; heuristic, not semantic equivalence'})
    logging.info('[2/4] Label conflicts precisely and add formatting control')
    rows=[r for r in load(HERE/'data/counterfactual_records.jsonl') if r['transformation_type']!='format_reordered']; additions=[]
    for r in rows:
        r['conflict_axes']=[]
        r['action_supervision_admitted']=(r['transformation_type']=='original' and r['split']=='train')
        if r['transformation_type'] in ['wrong_goal_argument','wrong_step_instruction_argument']:
            arg=r['transformation_parameters']['old']
            if arg in r['original_context']['goal'] and arg in r['original_context']['step_instruction']:r['conflict_axes'].append('goal_instruction_literal_argument')
        if r['transformation_type']=='wrong_history_last_action':r['conflict_axes'].append('history_observed_source_prefix')
        if r['transformation_type']=='original':
            f=copy.deepcopy(r);f['record_id']=f['original_record_id']+'::format_reordered';f['transformation_type']='format_reordered';f['transformation_parameters']={'field_order':['step_instruction','history','goal'],'field_labels':['Step','Prior actions','Task goal'],'content_preserved':True};f['evidence_level']='deterministic_format_only';f['validation_status']='verified_transformation';f['action_supervision_admitted']=False;additions.append(f)
    rows+=additions
    with (HERE/'data/counterfactual_records.jsonl').open('w') as f:
        for r in rows:f.write(json.dumps(r,ensure_ascii=False)+'\n')
    stats=json.loads((HERE/'audit/pilot_statistics.json').read_text());stats['records']=len(rows);stats['transformations']=dict(collections.Counter(r['transformation_type'] for r in rows));stats['validation_status']=dict(collections.Counter(r['validation_status'] for r in rows));stats['explicit_conflict_axes']=dict(collections.Counter(a for r in rows for a in r['conflict_axes']))
    logging.info('[3/4] Prepare masked human review without target/box leakage')
    tasks=[t for t in json.loads((HERE/'human_review/tasks.json').read_text()) if t['data']['review_id']!='stage4-visual-am-candidate']
    # Additional candidate from a directly inspected source screenshot, with no invented coordinates/ID.
    base=next(t for t in tasks if t['data']['source_id']=='ac:1426:10')
    extra=copy.deepcopy(base);d=extra['data'];d['review_id']='stage4-visual-am-candidate';d['alternative_instruction']='Select AM.';d['partner_source_id']=None;d['prior_evidence']=[];d['candidate_provenance']='Assistant visual inspection of the unchanged screenshot: AM is visible beside selected PM; goal specifies 1 p.m. Executability and task-invalidity require independent review. No element ID or target box asserted.';tasks.append(extra)
    masked=[];lookup={}
    # One masked task per source anchor, even if multiple alternative candidates share it.
    for task in tasks:
        d=task['data'];sid=d['source_id']
        if sid in lookup:continue
        r=by[sid];prev=[x for x in ep[r['episode_id']] if x['step_id']<r['step_id']][-3:]
        hist=[ns['target'](x) for x in prev]
        rid='masked-'+hashlib.sha256(sid.encode()).hexdigest()[:12]
        visible='Goal: '+r['instruction']+'\nPrevious observed actions:\n'+json.dumps(hist,ensure_ascii=False)
        masked.append({'data':{'review_id':rid,'review_mode':'MASKED: identify possible next actions without seeing the step instruction or source action.','image':d['image'],'visible_context':visible}})
        lookup[sid]={'masked_review_id':rid,'source_id':sid,'episode_id':r['episode_id'],'screenshot_sha256':d['screenshot_sha256'],'adjudication_review_ids':[t['data']['review_id'] for t in tasks if t['data']['source_id']==sid]}
    dump(HERE/'human_review/tasks.json',tasks);dump(HERE/'human_review/masked_tasks.json',masked);dump(HERE/'human_review/private_adjudication_mapping.json',lookup)
    stats['human_review_tasks']=len(tasks);stats['masked_review_tasks']=len(masked);dump(HERE/'audit/pilot_statistics.json',stats)
    ev=json.loads((HERE/'audit/annotation_evidence.json').read_text());ev['prepared_tasks']=len(tasks);ev['masked_tasks']=len(masked);dump(HERE/'audit/annotation_evidence.json',ev)
    reps=[next(r for r in rows if r['transformation_type']==kind) for kind in sorted(stats['transformations'])]
    with (HERE/'data/representative_examples.jsonl').open('w') as f:
        for r in reps:f.write(json.dumps(r,ensure_ascii=False)+'\n')
    logging.info('[4/4] Complete: %d variants, %d adjudication candidates, %d masked tasks',len(rows),len(tasks),len(masked))
if __name__=='__main__':main()

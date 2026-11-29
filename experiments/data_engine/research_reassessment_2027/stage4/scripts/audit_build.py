"""Stage 4 CPU audit and conservative counterfactual pilot. Never opens sealed labels.
Uses Pillow/NumPy and the repository's existing 256-bit dHash implementation.
All inputs are allowlisted; outputs are confined to stage4. Resume image cache by byte hash.
"""
import ast, collections as C, concurrent.futures, copy, hashlib, json, logging, pathlib, re, sys
import numpy as np
from PIL import Image
HERE = pathlib.Path(__file__).resolve().parents[1]
ROOT = HERE.parents[3]
RR = HERE.parent
GO = ROOT / 'experiments/data_engine/second_dataset/gui_odyssey'
AC = ROOT / 'experiments/data_engine/v2/A/records.jsonl'
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(message)s')
log = logging.info
sha = lambda b: hashlib.sha256(b).hexdigest()
norm = lambda s: ' '.join((s or '').casefold().split())
def dump(name, obj):
    p = HERE / name; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')
def lines(path):
    with open(path) as f: return [json.loads(l) for l in f if l.strip()]
def write_lines(name, rows):
    p = HERE / name; p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('w') as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
def read(path): return json.loads(path.read_text())
def stable(r): return sha(('stage4-v1:' + r['source_id']).encode())
def overlap(a,b):
    x=set(re.findall(r'\w+',norm(a))); y=set(re.findall(r'\w+',norm(b)))
    return len(x&y)/len(x|y) if x|y else None

def main():
    log('[1/7] Verify official IDs, source hashes and raw eligible annotations')
    eligible=set(read(GO/'eligible_episode_ids.json')); sealed=set(read(GO/'sealed_episode_ids.json'))
    official={n:read(GO/f'raw/splits/{n}_split.json') for n in ('random','task','device','app')}
    clean=lambda ids:{x.removesuffix('.json') for x in ids}
    assert eligible==set.intersection(*(clean(v['train']) for v in official.values()))
    assert sealed==set.union(*(clean(v['test']) for v in official.values())) and not eligible&sealed
    go=lines(GO/'common/records_eligible.jsonl'); assert all(r['episode_id'] in eligible for r in go)
    bygo={r['source_id']:r for r in go}; assert len(bygo)==len(go)
    byep=C.defaultdict(list)
    for r in go: byep[r['episode_id']].append(r)
    # Compile only the pure existing action conversion function; do not execute adapter's I/O.
    tree=ast.parse((GO/'scripts/adapter.py').read_text()); fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='target')
    ns={}; exec(compile(ast.Module(body=[fn],type_ignores=[]),'existing_adapter_target','exec'),ns)
    manifest=read(GO/'raw/annotations_manifest.json'); errs=C.Counter(); rawhash={}
    for j,e in enumerate(sorted(eligible)):
        p=GO/'raw/annotations'/f'{e}.json'; b=p.read_bytes(); rawhash[e]=sha(b)
        assert hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest()==manifest['files'][e]['git_blob_sha1']
        ep=json.loads(b); assert ep['episode_id']==e
        assert ep['step_length']==len(ep['steps'])
        for k,s in enumerate(ep['steps']):
            r=bygo[f'go:{e}:{k}']; expected=ns['target'](s)
            errs['action_mismatch'] += expected!=r['target']
            errs['history_mismatch'] += r['history']!=[ns['target'](z) for z in ep['steps'][max(0,k-3):k]]
            errs['instruction_mismatch'] += r['step_instruction']!=s.get('low_level_instruction')
            errs['goal_mismatch'] += r['goal']!=ep['task_info']['instruction']
            errs['noncontiguous_steps'] += s['step']!=k
            errs['missing_screenshot'] += not (ROOT/r['screenshot']).is_file()
        if (j+1)%1000==0: log('raw eligible episodes verified %d/%d',j+1,len(eligible))
    assert not any(errs.values()), errs
    log('Verified %d episodes / %d rows, no action/history conversion errors',len(eligible),len(go))
    sources={}; sets={}
    for dataset,base in [('android_control',RR/'lora/data'),('gui_odyssey',GO/'train/data')]:
        man=read(base/'manifest.json')
        for name,split in [('train_subset.jsonl','train'),('eval_validation.jsonl','validation'),('eval_probe_labelled.jsonl','probe')]:
            p=base/name; assert sha(p.read_bytes())==man['files'][name]['sha256']
            rr=lines(p)
            for r in rr:
                r['dataset_id']=dataset; r['audit_split']=split; r['source_file']=str(p.relative_to(ROOT)); r['source_file_sha256']=sha(p.read_bytes()) if False else man['files'][name]['sha256']
                if dataset=='gui_odyssey':
                    assert r['episode_id'] in eligible and r['episode_id'] not in sealed
                    src=bygo[r['source_id']]
                    for f in ['target','history','goal','step_instruction','screenshot']: assert r[f]==src[f]
                    r['source_annotation_sha256']=rawhash[r['episode_id']]
                sources[r['source_id']]=r
            sets[(dataset,split)]=rr
        eps=[{r['episode_id'] for r in sets[dataset,s]} for s in ['train','validation','probe']]
        assert not any(eps[a]&eps[b] for a,b in [(0,1),(0,2),(1,2)])
    sp=read(GO/'splits/dev_split_v1.json')
    assert set(sp['train_subset_steps'])=={r['source_id'] for r in sets['gui_odyssey','train']}
    assert set(sp['dev_steps'])=={r['source_id'] for r in sets['gui_odyssey','validation']}
    assert not set(sp['dev_episodes'])&set(sp['train_pool_episodes'])
    # This prepared source pool is explicitly train + validation, not the raw all-split shards.
    ac=lines(AC); assert all(r['split'] in ('train','validation') for r in ac)
    byac={r['source_id']:r for r in ac}; ac_ep=C.defaultdict(list)
    for r in ac: ac_ep[r['episode_id']].append(r)
    ac_gaps=[]
    for r in sources.values():
        if r['dataset_id']!='android_control': continue
        original=byac[r['source_id']]; assert r['goal']==original['instruction'] and r['step_instruction']==original['step_instruction']
        r['source_provenance']=original['provenance']; r['source_hash']=original['source_hash']; r['apps']=[] if not original['app_id'] else [original['app_id']]
        prev=sorted([x['step_id'] for x in ac_ep[r['episode_id']] if x['step_id']<r['step_id']])[-3:]
        if prev and prev!=list(range(r['step_id']-len(prev),r['step_id'])): ac_gaps.append(r['source_id'])
    typing=[r for r in sets['gui_odyssey','validation'] if r['target']['action']=='type']
    typing_rows=[{'source_id':r['source_id'],'episode_id':r['episode_id'],'target_text':r['target']['text'],'goal':r['goal'], 'in_goal':norm(r['target']['text']) in norm(r['goal']), 'in_instruction':norm(r['target']['text']) in norm(r['step_instruction']), 'in_history':norm(r['target']['text']) in norm(json.dumps(r['history'],ensure_ascii=False))} for r in typing]
    write_lines('audit/gui_odyssey_typing_validation.jsonl',typing_rows)
    alltype=[r for r in go if r['target']['action']=='type' and norm(r['target']['text'])]
    summary={'eligible_episodes':len(eligible),'sealed_ids_only':len(sealed),'eligible_rows':len(go),'raw_source_checks':dict(errs),'split_counts':{f'{d}/{s}':{'rows':len(rs),'episodes':len({r['episode_id'] for r in rs})} for (d,s),rs in sets.items()},'typing_validation':{'n':len(typing),'in_goal':sum(r['in_goal'] for r in typing_rows),'not_in_goal':sum(not r['in_goal'] for r in typing_rows),'in_instruction':sum(r['in_instruction'] for r in typing_rows),'in_history':sum(r['in_history'] for r in typing_rows),'episodes':len({r['episode_id'] for r in typing_rows}),'episodes_in_goal':len({r['episode_id'] for r in typing_rows if r['in_goal']}),'episodes_not_in_goal':len({r['episode_id'] for r in typing_rows if not r['in_goal']})},'typing_eligible':{'n':len(alltype),'in_instruction':sum(norm(r['target']['text']) in norm(r['step_instruction']) for r in alltype),'in_goal':sum(norm(r['target']['text']) in norm(r['goal']) for r in alltype)},'ac_noncontiguous_history_source_ids':ac_gaps,'test_labels_opened':False,'semantic_embeddings_validated':False}
    dump('audit/source_audit.json',summary)
    log('[2/7] Typing validation %s',summary['typing_validation'])
    # Hash all matched rows and all GUIOdyssey validation-episode images, to catch unscored step overlap.
    shots={r['screenshot']:r for r in sources.values()}
    for r in go:
        if r['episode_id'] in set(sp['dev_episodes']): shots.setdefault(r['screenshot'],r)
    sys.path.insert(0,str(ROOT/'experiments/data_engine/v2'))
    from dhash_screens import dh
    cachepath=HERE/'audit/image_cache.jsonl'; cache={r['path']:r for r in lines(cachepath)} if cachepath.exists() else {}
    def image_info(item):
        path,r=item; p=ROOT/path; b=p.read_bytes(); h=sha(b)
        if path in cache and cache[path]['sha256']==h: return cache[path]
        with Image.open(p) as im:
            rgb=im.convert('RGB'); wh=rgb.size; pix=sha(str(wh).encode()+rgb.tobytes())
        _,bits=dh((h,path)); assert bits is not None
        return {'path':path,'sha256':h,'pixel_sha256':pix,'width':wh[0],'height':wh[1],'dhash':[int(x) for x in bits]}
    with cachepath.open('w') as f, concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for j,v in enumerate(pool.map(image_info,sorted(shots.items()))):
            cache[v['path']]=v; f.write(json.dumps(v)+'\n'); f.flush()
            if (j+1)%250==0: log('images hashed %d/%d',j+1,len(shots))
    dimension_bad=set()
    for r in sources.values():
        im=cache[r['screenshot']]; assert im['sha256']==r['screenshot_sha256']
        if (im['width'],im['height'])!=(r['width'],r['height']):dimension_bad.add((r['dataset_id'],r['episode_id']))
    dump('audit/dimension_quarantine_episodes.json',sorted(dimension_bad))
    log('Quarantining %d episodes for source/image dimension mismatch',len(dimension_bad))
    log('[3/7] Exact and perceptual duplicate audit on %d images',len(shots))
    pop=np.array([int(i).bit_count() for i in range(256)],dtype=np.uint8)
    blocked=set(dimension_bad); duplicates={}; nearrows=[]
    for ds in ['android_control','gui_odyssey']:
        tr=sets[ds,'train']; va=sets[ds,'validation']
        if ds=='gui_odyssey': va=[r for r in go if r['episode_id'] in set(sp['dev_episodes'])]
        tb=np.array([cache[r['screenshot']]['dhash'] for r in tr],dtype=np.uint64)
        pixel_to_tr=C.defaultdict(list)
        for r in tr: pixel_to_tr[cache[r['screenshot']]['pixel_sha256']].append(r)
        exact=[]; near=[]
        for r in va:
            ci=cache[r['screenshot']]; matches=pixel_to_tr[ci['pixel_sha256']]
            for t in matches:
                blocked.add((ds,t['episode_id'])); exact.append({'validation':r['source_id'],'train':t['source_id']})
            dist=pop[np.bitwise_xor(tb,np.array(ci['dhash'],dtype=np.uint64)).view(np.uint8)].reshape(len(tr),32).sum(1)
            ix=np.flatnonzero(dist<=2)
            for i in ix: blocked.add((ds,tr[i]['episode_id']))
            if len(ix): near.append({'source_id':r['source_id'],'min_hamming':int(dist.min()),'train_source_ids':[tr[i]['source_id'] for i in ix]})
        duplicates[ds]={'train_rows':len(tr),'validation_rows_checked':len(va),'exact_cross_split_pairs':len(exact),'near_validation_rows_hamming_le2':len(near),'quarantined_train_episodes':sum(d==ds for d,e in blocked),'train_byte_duplicate_excess':len(tr)-len({cache[r['screenshot']]['sha256'] for r in tr}),'validation_byte_duplicate_excess':len(va)-len({cache[r['screenshot']]['sha256'] for r in va}),'exact_examples':exact[:20]}
        write_lines(f'audit/{ds}_near_duplicates.jsonl',near)
    dump('audit/duplicate_audit.json',duplicates); dump('audit/quarantine_train_episodes.json',sorted(blocked))
    log('Duplicate audit %s',duplicates)
    log('[4/7] Select outcome-blind pilot by hash; one source per episode; train quarantine applied')
    chosen=[]
    for ds,split,n in [('android_control','train',400),('android_control','validation',100),('gui_odyssey','train',200),('gui_odyssey','validation',100)]:
        used=set(); seen_pixels=set()
        for r in sorted(sets[ds,split],key=stable):
            if (ds,r['episode_id']) in blocked or r['episode_id'] in used: continue
            pix=cache[r['screenshot']]['pixel_sha256']
            if pix in seen_pixels or r['source_id'] in ac_gaps: continue
            if not r['goal'] or not r['step_instruction']: continue
            used.add(r['episode_id']); seen_pixels.add(pix); chosen.append(r)
            if len(used)==n: break
    records=[]; metrics=[]
    for r in chosen:
        ds=r['dataset_id']; t=r['target']; arg=t.get('text',t.get('app_name','')); hist=r['history']
        met={'original_record_id':r['source_id'],'dataset_id':ds,'split':r['audit_split'],'episode_id':r['episode_id'],'argument_in_goal':bool(norm(arg) and norm(arg) in norm(r['goal'])) if arg else None,'argument_in_instruction':bool(norm(arg) and norm(arg) in norm(r['step_instruction'])) if arg else None,'argument_in_history':bool(norm(arg) and norm(arg) in norm(json.dumps(hist,ensure_ascii=False))) if arg else None,'goal_instruction_jaccard':overlap(r['goal'],r['step_instruction']),'app_names_in_goal_and_instruction':[a for a in r.get('apps',[]) if norm(a) in norm(r['goal']) and norm(a) in norm(r['step_instruction'])],'app_metadata_available':bool(r.get('apps')),'history_repeats_action_type':hist[-1]['action']==t['action'] if hist else None,'history_repeats_full_action':hist[-1]==t if hist else None,'semantic_overlap':None,'independent_functional_equivalence':None,'actual_recovery':None}
        metrics.append(met)
        ctx={f:copy.deepcopy(r[f]) for f in ['goal','history','step_instruction']}
        def add(kind,params,new,tax,evidence,decision='retain_source_action_as_reference; identifiability_not_established',status='verified_transformation',wrong_action=None):
            records.append({'record_id':r['source_id']+'::'+kind,'original_record_id':r['source_id'],'group_id':r['source_id'],'dataset_id':ds,'episode_id':r['episode_id'],'split':r['audit_split'],'screenshot':r['screenshot'],'screenshot_sha256':r['screenshot_sha256'],'original_context':ctx,'context':new,'ground_truth_action':t,'transformation_type':kind,'transformation_parameters':params,'source_provenance':{k:r[k] for k in ['source_file','source_file_sha256','source_annotation_sha256','source_provenance','source_hash'] if k in r},'taxonomy':tax,'expected_decision':decision,'evidence_level':evidence,'validation_status':status,'availability':{f:new[f] is not None and new[f]!='[MISSING]' for f in ctx},'wrong_action':wrong_action,'action_supervision_admitted':kind=='original','reliability_labels':{f:('missing' if new[f] is None or new[f]=='[MISSING]' else 'source_backed' if new[f]==ctx[f] else 'transformed_not_semantically_verified') for f in ctx}})
        add('original',{},copy.deepcopy(ctx),['valid_original_context'],'publisher_demonstration; no_new_human_verification','source_demonstration_action','source_verified')
        for mask in range(1,8):
            fields=[f for j,f in enumerate(ctx) if mask&(1<<j)]; new=copy.deepcopy(ctx)
            for f in fields:new[f]=None
            add('remove_'+'_'.join(fields),{'fields':fields},new,['missing_context'],'deterministic_field_removal')
        for f in ctx:
            new=copy.deepcopy(ctx);new[f]='[MISSING]';add('marker_'+f,{'field':f,'marker':'[MISSING]'},new,['missing_context'],'deterministic_explicit_marker')
        # Deliberate token-level redundancy does not assert independently sufficient evidence.
        new=copy.deepcopy(ctx);new['step_instruction']=ctx['step_instruction']+'\n'+ctx['step_instruction']
        add('repeat_instruction',{'copies':2},new,['redundant_context'],'exact_copy','source_demonstration_action')
        new=copy.deepcopy(ctx); new['goal']=ctx['goal']+'\nStep reminder: '+ctx['step_instruction']
        add('goal_append_instruction',{'source_field':'step_instruction','destination_field':'goal'},new,['redundant_context'],'exact_cross_field_copy; label_conditioned_artificial_redundancy','source_demonstration_action')
        # Typed-argument contradictions are defined only with a unique exact argument occurrence.
        if t['action']=='type' and norm(arg) and len(arg)>=2:
            alt=arg[::-1] if arg[::-1]!=arg else arg+'x'; wrong={'action':'type','text':alt}
            for f in ['step_instruction','goal']:
                if ctx[f].count(arg)!=1:continue
                new=copy.deepcopy(ctx);new[f]=ctx[f].replace(arg,alt)
                add('wrong_'+f+'_argument',{'field':f,'old':arg,'new':alt,'justification':'A unique literal source target argument was replaced; requested text differs from the recorded target. No claim that the goal remains authoritative when corrupted.'},new,['contradictory_context'],'literal_argument_incompatibility',status='verified_action_conflict_not_semantic_recovery',wrong_action=wrong)
        if hist:
            new=copy.deepcopy(ctx); old=copy.deepcopy(hist[-1]); new['history'][-1]={'action':'back'} if old['action']!='back' else {'action':'home'}
            add('wrong_history_last_action',{'old':old,'new':new['history'][-1],'justification':'Changed the last observed action type, contradicting the stored demonstration prefix; downstream decision relevance unknown.'},new,['contradictory_context'],'source_prefix_mismatch',status='verified_provenance_conflict')
    write_lines('data/counterfactual_records.jsonl',records);write_lines('data/redundancy_metrics.jsonl',metrics)
    write_lines('data/originals.jsonl',chosen)
    log('[5/7] Pilot %d groups / %d variants',len(chosen),len(records))
    # Preserve Project12 evidence, but never turn valid alternative intent into false intent automatically.
    reviews=lines(ROOT/'experiments/data_engine/v2/R2/project12_normalized_live.json')
    tasks=read(ROOT/'experiments/data_engine/v2/R2/tasks_v2.json'); taskmap={x['data']['source_id']:x['data'] for x in tasks}
    reviewtasks=[]
    # Prioritize the two human-localized examples, then 22 other existing proposals.
    ordered=sorted(tasks,key=lambda x:(x['data']['source_id'] not in {z['source_id'] for z in reviews},sha(x['data']['source_id'].encode())))
    for task in ordered[:24]:
        d=task['data']; source=byac.get(d['source_id']); partner=byac.get(d['partner_source_id'])
        if not source or not partner: continue
        assert source['split']=='train' and partner['split']=='train'
        old=[x for x in reviews if x['source_id']==d['source_id']]
        reviewtasks.append({'data':{'review_id':'stage4-'+d['task_key'],'source_id':d['source_id'],'partner_source_id':d['partner_source_id'],'image':d['image'],'goal':source['instruction'],'original_instruction':d['source_instruction'],'alternative_instruction':d['alternative_instruction'],'source_action':source['action'],'screenshot_sha256':d['image_sha256'],'source_image_path':source['screenshot']['path'],'prior_evidence':old,'taxonomy':'ambiguous_or_unverified_context','review_split':'review_only','questions':['Are both named controls visible and independently executable?','Is the alternative actually inconsistent with the episode goal and completed prefix, or merely another valid order?','Can goal plus history alone identify the original next action?','Does the supplied evidence justify recovery, clarification, or an unresolved label?']}})
    dump('human_review/tasks.json',reviewtasks)
    dump('audit/annotation_evidence.json',{'project9':'local verification: ten tasks, zero annotations at saved snapshot; not proof of current live state','project12_reviewed':len(reviews),'project13':'synthetic schema-validation annotation; excluded','near_miss_semantically_verified':0,'prepared_tasks':len(reviewtasks),'uploaded':False,'existing_projects_modified':False})
    # Invariants across every generated row, not just examples.
    ids=set(); split_per_ep=C.defaultdict(set)
    for v in records:
        assert v['record_id'] not in ids;ids.add(v['record_id']); split_per_ep[(v['dataset_id'],v['episode_id'])].add(v['split'])
        assert v['ground_truth_action']==sources[v['original_record_id']]['target']
        assert v['screenshot']==sources[v['original_record_id']]['screenshot']
        if v['split']=='train':assert (v['dataset_id'],v['episode_id']) not in blocked
    assert all(len(x)==1 for x in split_per_ep.values())
    stats={'groups':len(chosen),'records':len(records),'by_dataset_split':dict(C.Counter(r['dataset_id']+'/'+r['audit_split'] for r in chosen)),'by_action':dict(C.Counter(r['dataset_id']+'/'+r['target']['action'] for r in chosen)),'transformations':dict(C.Counter(v['transformation_type'] for v in records)),'validation_status':dict(C.Counter(v['validation_status'] for v in records)),'same_episode_cross_split':0,'sealed_episode_records':0,'near_miss_verified':0,'human_review_tasks':len(reviewtasks),'action_supervision':'original only; variants remain evaluation/reference until identifiability reviewed'}
    dump('audit/pilot_statistics.json',stats)
    dump('audit/split_integrity.json',{'episode_overlap':0,'all_variants_follow_source_split':True,'quarantined_train_episodes':len(blocked),'pilot_train_episodes':sum(r['audit_split']=='train' for r in chosen),'pilot_validation_episodes':sum(r['audit_split']=='validation' for r in chosen),'held_out_variants_in_train':0,'official_test_labels_read':False,'scope':'matched train subset vs validation; all GO validation-episode screens; full unused train pool is not image-audited'})
    write_lines('data/representative_examples.jsonl',[next(v for v in records if v['transformation_type']==k) for k in sorted({v['transformation_type'] for v in records})])
    log('[6/7] All group/split/target/image invariants passed')
    dump('audit/input_hashes.json',{str(p.relative_to(ROOT)):sha(p.read_bytes()) for p in [AC,GO/'common/records_eligible.jsonl',GO/'splits/dev_split_v1.json',GO/'eligible_episode_ids.json',GO/'sealed_episode_ids.json',ROOT/'experiments/data_engine/v2/R2/project12_normalized_live.json',ROOT/'experiments/data_engine/v2/R2/tasks_v2.json']})
    log('[7/7] Audit/build complete; no model inference, training, CUDA or external writes')
if __name__=='__main__':
    try:main()
    except Exception:logging.exception('Stage4 pipeline failed; inspect last completed stage');raise

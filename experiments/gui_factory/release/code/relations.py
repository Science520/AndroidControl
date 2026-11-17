"""Evidence-separated incremental relation store and bounded human-review queue."""
import collections,itertools,json,shutil,sqlite3,time
import numpy as np
from sklearn.neighbors import NearestNeighbors
from common import *
O=BASE/'runs/relations_v1';O.mkdir(parents=True,exist_ok=True);E=BASE/'runs/representations_v1';rows=list(readl(BASE/'datasets/unified_v2/pilot.jsonl'));assert all(r['split']!='test' for r in rows);byid={r['source_id']:r for r in rows};teacher={r['source_id']:r for r in readl(BASE/'runs/teacher_v1/candidates.jsonl')};start=time.monotonic()
if (O/'manifest.json').exists():
 for f in json.loads((O/'manifest.json').read_text())['files']:assert sha(O/f['path'])==f['sha256']
 raise SystemExit(0)
log('1/4 source exact-duplicate index and bounded-memory cosine neighbors')
visual=np.load(E/'screenshot_embeddings.npy',mmap_mode='r');image_index=json.loads((E/'screenshot_index.json').read_text());imap={s['sha256']:i for i,s in enumerate(image_index)};text=np.load(E/'instruction_embeddings.npy',mmap_mode='r');assert len(text)==len(rows);assert np.isfinite(visual).all() and np.isfinite(text).all();v=np.stack([visual[imap[r['screenshot']['sha256']]] for r in rows]);index=NearestNeighbors(n_neighbors=min(6,len(rows)),metric='cosine',algorithm='brute').fit(v);dist,neighbors=index.kneighbors(v)
(O/'embedding_index').mkdir(exist_ok=True);np.save(O/'embedding_index/vectors.npy',v);save(O/'embedding_index/index.json',{'backend':'sklearn exact cosine, chunkable queries; no approximate-scale throughput claim','source_ids':[r['source_id'] for r in rows],'neighbors':neighbors.tolist(),'cosine_distances':dist.tolist(),'query_code':'NearestNeighbors(metric="cosine", algorithm="brute").fit(np.load("vectors.npy", mmap_mode="r"))'})
dup=collections.defaultdict(list)
for r in rows:dup[r['screenshot']['sha256']].append(r['source_id'])
save(O/'duplicate_index.json',dict(dup));edges={}
def edge(src,dst,kind,channel,evidence,confidence=None,status='candidate'):
 if src==dst:return
 a,b=byid[src],byid[dst];assert a['split']==b['split'],'cross-split relation prohibited'
 payload={'src':src,'dst':dst,'type':kind,'evidence_channel':channel,'evidence':evidence,'confidence':confidence,'confidence_calibrated':False,'status':status,'human_approved':False};eid=digest([src,dst,kind,channel,evidence]);edges[eid]={'relation_id':eid,**payload}
for i,r in enumerate(rows):
 for distance,j in zip(dist[i][1:],neighbors[i][1:]):
  other=rows[int(j)]
  if r['split']!=other['split']:continue
  edge(r['source_id'],other['source_id'],'uncertain_relation','frozen_model_representation',{'hypothesis':'visually_similar_state','cosine_similarity':float(1-distance),'encoder_manifest':sha(E/'manifest.json')})
  ts=float(np.dot(text[i],text[int(j)]))
  if r['instruction']!=other['instruction'] and ts>.9:edge(r['source_id'],other['source_id'],'uncertain_relation','frozen_model_representation',{'hypothesis':'paraphrase_candidate_not_equivalence','text_cosine':ts})
# Temporal structure follows source episode/step evidence, never arbitrary image order.
lookup={(r['dataset_id'],r['episode_id'],r['step_id']):r for r in rows}
for r in rows:
 nxt=lookup.get((r['dataset_id'],r['episode_id'],r['step_id']+1))
 if nxt and r['next_screenshot'] and r['next_screenshot']['sha256']==nxt['screenshot']['sha256']:edge(r['source_id'],nxt['source_id'],'temporal_dependency','source',{'step_ids':[r['step_id'],nxt['step_id']],'source_hash':r['source_hash'],'next_image_sha256':nxt['screenshot']['sha256']},status='observed_source_sequence')
for ids in dup.values():
 for x,y in itertools.combinations(ids,2):
  a,b=byid[x],byid[y]
  if a['split']!=b['split']:continue
  if a['instruction']==b['instruction'] and a['action']!=b['action']:edge(x,y,'potential_conflict','source',{'same_image_and_instruction':True,'different_raw_actions':True,'interpretation':'may reflect context or source error, not adjudicated'})
  elif a['instruction']!=b['instruction']:edge(x,y,'uncertain_relation','source',{'same_image':True,'different_instruction':True,'complementarity':'not established by coordinates or text alone'})
def kind(r):
 a=r['action'] or {};return a.get('action_type',a.get('action',a.get('arguments',{}).get('action','unknown')))
for r in rows:
 peers=[s for s in rows if s['dataset_id']==r['dataset_id'] and s['split']==r['split'] and kind(s)==kind(r) and s['source_id']!=r['source_id']][:3]
 for s in peers:edge(r['source_id'],s['source_id'],'action_similarity','source',{'basis':'same literal action name within same dataset','action_name':kind(r),'does_not_imply_same_intent_or_target':True},status='observed_action_type')
log(f'2/4 persist {len(edges)} evidence-bearing edges with immutable run snapshot and incremental store')
def write_db(path):
 c=sqlite3.connect(path);c.execute('create table if not exists nodes(id text primary key, dataset text, episode text, split text, image_sha text, payload text)');c.execute('create index if not exists image_idx on nodes(image_sha)');c.execute('create index if not exists episode_idx on nodes(dataset,episode)');c.execute('create table if not exists relations(id text primary key, src text, dst text, type text, evidence_channel text, payload text)');c.execute('create index if not exists src_idx on relations(src)');c.execute('create index if not exists type_idx on relations(type)')
 for r in rows:c.execute('insert or ignore into nodes values(?,?,?,?,?,?)',(r['source_id'],r['dataset_id'],r['episode_id'],r['split'],r['screenshot']['sha256'],json.dumps(r)))
 for eid,e in edges.items():c.execute('insert or ignore into relations values(?,?,?,?,?,?)',(eid,e['src'],e['dst'],e['type'],e['evidence_channel'],json.dumps(e)))
 c.commit();assert c.execute('pragma integrity_check').fetchone()[0]=='ok';c.close()
write_db(O/'relations.sqlite3');write_db(BASE/'queue/relations.sqlite3');jsonl(O/'relations.jsonl',edges.values())
log('3/4 rank human candidates without importing into or modifying existing projects')
degree=collections.Counter(e['src'] for e in edges.values());ranked=[]
for i,r in enumerate(rows):
 pred=teacher.get(r['source_id']);invalid=int(pred is not None and not pred['parsed']['output_valid']);uncertainty=min(1,pred['first_token_entropy_nats']/10) if pred else None;novelty=float(dist[i][1]) if len(rows)>1 else 1;ambiguity=int(r['provenance']['instruction_scope']!='source_step_instruction');score=3*invalid+(uncertainty or 0)+novelty+0.5*ambiguity+min(degree[r['source_id']],10)/10
 ranked.append({'source_id':r['source_id'],'score':score,'components':{'invalid_teacher':invalid,'uncertainty':uncertainty,'visual_novelty':novelty,'instruction_scope_ambiguity':ambiguity,'relation_degree':degree[r['source_id']],'model_disagreement':None,'contrast_coverage':None,'expected_annotation_value':'unvalidated proxy'},'human_approved':False})
chosen=[];counts=collections.Counter();seen_images=set();selected_indices=[]
for item in sorted(ranked,key=lambda x:(-x['score'],x['source_id'])):
 r=byid[item['source_id']];ep=(r['dataset_id'],r['episode_id']);i=next(i for i,x in enumerate(rows) if x['source_id']==r['source_id'])
 if counts[ep]>=2 or r['screenshot']['sha256'] in seen_images:continue
 if any(float(np.dot(v[i],v[j]))>0.995 for j in selected_indices):continue
 chosen.append(item);counts[ep]+=1;seen_images.add(r['screenshot']['sha256']);selected_indices.append(i)
 if len(chosen)==10:break
save(O/'prioritization.json',{'formula':'3*invalid + entropy/10 capped1 + nearest cosine distance + .5*episode_goal_flag + min(relation_degree,10)/10','predeclared_selection_budget':10,'per_episode_cap':2,'near_duplicate_suppression':'visual cosine >.995; heuristic, uncalibrated','candidates':ranked,'selected':chosen})
# Self-contained import package; no live Label Studio project/API writes.
review=O/'human_review';(review/'images').mkdir(parents=True,exist_ok=True);tasks=[]
for item in chosen:
 r=byid[item['source_id']];name=r['screenshot']['sha256']+'.png';shutil.copyfile(ROOT/r['screenshot']['path'],review/'images'/name)
 tasks.append({'data':{'source_id':r['source_id'],'image':'/data/local-files/?d=images/'+name,'instruction':r['instruction'],'image_sha256':r['screenshot']['sha256'],'instruction_sha256':digest(r['instruction'])}})
save(review/'label_studio_tasks.json',tasks)
(review/'label_config.xml').write_text('''<View><Header value="Visual identification only; source/teacher candidates are not approved labels"/><Text name="instruction" value="$instruction"/><Image name="image" value="$image"/><RectangleLabels name="regions" toName="image" canRotate="false"><Label value="visual_target_region" background="#2563eb"/></RectangleLabels><Header value="No interaction replay: functional coverage remains not_assessed"/><Choices name="decision" toName="image" choice="single" required="true"><Choice value="approved"/><Choice value="rejected"/><Choice value="needs_context"/></Choices><TextArea name="notes" toName="image" required="true"/></View>''')
(review/'README.md').write_text('Create a NEW Label Studio project; do not import into Projects1–8. Serve this human_review directory as a local-files document root in a separate service, or copy only the hash-named images to an authorized existing local-files images directory with checksum verification. Import label_studio_tasks.json and label_config.xml. No predictions, source actions, boxes, model scores or thoughts appear in annotator data. Rank/evidence is evaluator-only. Human submission must pass review_ingest.py before entering any new immutable checkpoint. Existing Projects1–8 and sealed pilot remain untouched.\n')
metrics={'nodes':len(rows),'edges':len(edges),'types':dict(collections.Counter(e['type'] for e in edges.values())),'exact_duplicate_clusters':sum(len(v)>1 for v in dup.values()),'queue_size':len(chosen),'seconds':time.monotonic()-start,'confirmed_complementarity':0,'human_approved_relations':0};save(O/'metrics.json',metrics);seal(O,{'kind':'evidence_separated_relations_v1','representation_manifest':sha(E/'manifest.json'),'metrics':metrics});log('4/4 relation store and annotation import queue complete '+str(metrics))

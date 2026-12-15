from pathlib import Path as P
import collections as c,random,hashlib,json,sys,math,ast,time,concurrent.futures
import numpy as np
d=P(__file__).resolve().parent;r=d.parent;s=r/'stage5';m=s/'math_discovery';a=r/'lora';b=r/'stage3/dose_response';root=r.parents[2];v=root/'experiments/gui_factory/resource_manager'
sys.path.insert(0,str(b))
import ctx_common as ctx
files={}
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def mark(p):
 if p not in files:files[p]=digest(p)
 return files[p]
def read(p):
 mark(p);return p.read_text()
def j(p):return json.loads(read(p))
def lines(p):return [json.loads(x) for x in read(p).splitlines()]
def log(*x):print(time.ctime(),*x,flush=True)
def freeze(): (d/'input_hashes.json').write_text(json.dumps({str(k.relative_to(root)):v for k,v in sorted(files.items())},indent=1))
for p in [r/'stage3',r/'stage4',r/'next_stage',s,m,s/'stage_a_v2',m/'claude_independent',v/'v5_selective',b,r/'cross_condition',a]:
 for glob in ['*.md','*.py']:
  for f in p.glob(glob):mark(f)
for f in [v/'v3/holders.py',s/'stage_a_execution_report.md',r/'stage3/ctx_results.json',s/'stage_a_v2/manifest.json',m/'counterexample_suite.jsonl',*list((m/'claude_independent').glob('e*.json'))]:mark(f)
for f,h in j(s/'stage_a_v2/seal.json').items():assert mark(root/f)==h
base=lines(a/'data/train_subset.jsonl');by={z['source_id']:z for z in base}
assert len(by)==4000 and all(z['split']=='train' for z in base)
assert mark(r.parent/'v2/A/records.jsonl')==j(a/'data/manifest.json')['source_records_sha256']
assert mark(a/'data/train_subset.jsonl')==j(b/'data/manifest.json')['source_train_sha256']
val=lines(a/'data/eval_validation.jsonl');ids=[z['source_id'] for z in val];vy=dict(zip(ids,val))
assert all(z['split']=='validation' for z in val)
log('train/validation',len(base),len(val),len(set(z['episode_id'] for z in val)))
seeds=range(20261125,20261128)
conds=dict(A='screen',B='goal_history',C='step',M='mix50',L='lowlevel')
for k,cond in conds.items():
 home=b if k in 'ML' else a
 f=home/'data'/('train_'+cond+'.jsonl' if k in 'ML' else 'train_subset.jsonl')
 assert mark(f)==j(home/'data/manifest.json')['files'][f.name]['sha256']
 data=lines(f);assert all(all(t[key]==z[key] for key in z) for t,z in zip(data,base,strict=True))
 for seed in seeds:
  run=home/'runs'/f'{cond}_seed{seed}';conf=j(run/'config.json')
  assert j(run/'result.json')['completed'] and conf['seed']==seed
  assert conf['data_manifest_sha256']==mark(home/'data/manifest.json')
  ex=lines(run/'exposures.jsonl');rng=random.Random(seed);order=[]
  for _ in range(2):
   idx=list(range(len(data)));rng.shuffle(idx);order.extend([data[i] for i in idx])
  assert all(e['source_id']==z['source_id'] and e['screenshot_sha256']==z['screenshot_sha256'] for e,z in zip(ex,order,strict=True))
  if k in 'ML':
   assert j(run/'wrapper.json')['true_condition']==cond
   logs=[x for x in lines(run.with_suffix('.prompts.jsonl')) if x['source_id'] in by]
   fn=ctx.train_text('mix' if k=='M' else 'lowlevel')
   assert all(x['source_id']==z['source_id'] and x['user_text_sha256']==hashlib.sha256(fn(z,'step').encode()).hexdigest() for x,z in zip(logs,order,strict=True))
  else:assert conf['condition']==cond
  assert conf['source_code_sha256'] in [mark(a/'train_masked.py'),mark(a/'train_masked.seed1_frozen.py')]
  for cp in sorted(run.glob('checkpoint-*')):
   manifest=j(cp/'manifest.json')
   for name,h in manifest['files'].items():assert mark(cp/name)==h
  assert manifest['step']==2000
  log(k,seed,len(ex),sum(z.get('ctx_step',k in 'CL') for z in order),'instruction exposures',conf['source_code_sha256']==mark(a/'train_masked.py'),'current code hash')
freeze()
t=ast.parse(read(a/'train_masked.py'));RADIUS=.14
exec(compile(ast.Module([x for x in t.body if isinstance(x,ast.FunctionDef) and x.name in ['strict','valid','score']],[]),'train_masked','exec'))
def parse(x):
 try:return strict(x['raw_output'])
 except Exception:return {}
def pred(k,cell):
 out=[]
 for seed in seeds:
  tag=conds[k]+'_seed'+str(seed)
  if cell==dict(A='I0',B='I2',C='I3',M='I3',L='I4')[k]:f=(b if k in 'ML' else a)/'runs'/tag/'predictions_validation.jsonl'
  else:
   opts=[x/tag/cell/'validation.jsonl' for x in [r/'cross_condition/predictions',r/'cross_condition/wrong_instruction/runs/wi_20261127a/predictions',b/'evals/ctx_20261128b/predictions']]
   f=next(x for x in opts if x.exists())
  rows=lines(f);assert [x['source_id'] for x in rows]==ids
  out.append(rows)
 return out
def correct(rows):return np.array([[bool(u:=parse(x)) and score(u,vy[x['source_id']]['target'])[1] for x in row] for row in rows])
def count(y):return [y.sum(),y.size,round(y.mean()*100,3)]
for k in conds:
 for cell in ['I0','I1','I2','I3']+(['I4'] if k=='L' else []):log(k,cell,count(correct(pred(k,cell))))
mask=(correct(pred('L','I2')).sum(0)>=2)&np.array([x['target']['action']!='wait' for x in val])
log('selected',mask.sum(),len(set(z['episode_id'] for z,i in zip(val,mask) if i)))
for k,cell in [('A','I3'),('C','I3'),('M','I3'),('L','I3'),('L','I4'),('B','random')]:
 w=pred(k,cell+'_wrongstep_mismatched' if cell!='random' else 'I3_wrongstep_random')
 donor=[vy[x['donor_source_id']] for x in w[0]]
 assert all([z['donor_source_id'] for z in row]==[z['source_id'] for z in donor] for row in w)
 diff=np.array([x['target']['action']!=z['target']['action'] for x,z in zip(val,donor)])
 follow=np.array([[parse(x).get('action')==y['target']['action'] for x,y in zip(row,donor)] for row in w])
 log(k,cell,'different types',sum(diff),'follow',count(follow[:,diff]),'true',count(correct(w)[:,diff]),'selected',count(correct(w)[:,mask]),count(follow[:,mask]))
freeze()
key=lines(s/'stage_a_v2/key.jsonl');cases=lines(s/'stage_a_v2/cases.jsonl')
assert len(set(x['episode'] for x in key))==600 and not set(x['episode'] for x in key)&set(x['episode_id'] for x in base)
cf=m/'claude_independent'
pairs=lines(cf/'claude_paired_counterfactuals.jsonl');intact={x['seed_key']:x for x in pairs if x['condition']=='intact'}
assert len(intact)==600 and all(all(x[f]==intact[x['seed_key']][f] for f in ['source','episode','screenshot_sha256','history','step_instruction','value']) for x in pairs)
log('CF',len(pairs),sum(x['validator_pass'] for x in pairs),c.Counter(x['condition'] for x in pairs))
aud=lines(cf/'independent_claude_audit.jsonl');log('review',c.Counter(x['valid_intervention'] for x in aud),c.Counter(x['naturalness'] for x in aud if x['condition']=='argument_removed'),len(lines(cf/'validator_vs_audit_disagreements.jsonl')))
freeze()
def check(z):
 p=root/z['screenshot'];assert mark(p)==z['screenshot_sha256']
with concurrent.futures.ThreadPoolExecutor(8) as pool:list(pool.map(check,base+val+list(intact.values())))
log('source image associations',len(base+val)+len(intact))
freeze()

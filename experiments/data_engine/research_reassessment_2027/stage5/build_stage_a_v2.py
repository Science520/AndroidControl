"""Build paired cases, keep answers separate. Run in stage5."""
import sys,gzip,json,re,hashlib,random,collections
from pathlib import Path
sys.path.insert(0,'annotation')
from prepare import rows,p,root,rr,commit,sha
rng=random.Random(2027)
excluded={r['episode'] for r in json.load(open(p/'pilot.json'))}
def norm(s):return ' '.join(s.casefold().split())
def target(r):
 a=r['action'];t=a['action_type'];s=r['screenshot']
 if t in ('click','long_press'):return dict(action=t,x=round(a['x']/s['width'],4),y=round(a['y']/s['height'],4))
 if t=='input_text':return dict(action='type',text=a['text'])
 if t=='open_app':return dict(action=t,app_name=a['app_name'])
 if t=='scroll':return dict(action=t,direction=a['direction'])
 return dict(action={'navigate_back':'back','navigate_home':'home','wait':'wait'}[t])
def kind(v):
 if re.fullmatch(r'[\w.+-]+@[\w.-]+\.\w+',v):return 'email'
 if re.fullmatch(r'\d+',v):return 'integer'
 if re.fullmatch(r'[A-Za-z]+(?: [A-Za-z]+)*',v):return 'words'+str(min(4,len(v.split())))
 return None
def hist(seq,j):return [target(x) for x in seq[max(0,j-3):j]]
def match(v):return re.compile(r'(?<!\w)'+re.escape(v)+r'(?!\w)',re.I)
ax={}
for l in gzip.open('accessibility_tree/screen_text.jsonl.gz','rt'):
 e,j,h,s=json.loads(l)
 if e in rows:ax[e,j,h]=norm(s)
print('AX',len(ax))
options={'T1':[],'T2':[]}
for e,seq in rows.items():
 if e in excluded:continue
 for j,r in enumerate(seq):
  if r['action']['action_type']!='input_text':continue
  v=r['action']['text'].strip();g=r['instruction'];step=r['step_instruction'] or ''
  if len(v)<3 or len(match(v).findall(g))!=1:continue
  if j+1<len(seq):
   nxt=seq[j+1]
   if nxt['action']['action_type']=='click' and re.search(commit,nxt['step_instruction'] or '',re.I) and kind(v) and g==nxt['instruction'] and nxt['step_id']==r['step_id']+1:
    options['T2'].append((seq,j+1,v))
  text=ax[e,r['step_id'],r['screenshot']['sha256']]
  if text and norm(v) not in text and norm(v) not in norm(json.dumps(hist(seq,j),ensure_ascii=False)) and match(v).search(step):
   options['T1'].append((seq,j,v))
print('pool',[(k,len(v)) for k,v in options.items()])
cases=[];answers=[];seen=set();images=set()
for group in ['T2','T1']:
 rng.shuffle(options[group])
 for seq,j,v in options[group]:
  r=seq[j];e=r['episode_id'];im=r['screenshot'];g=r['instruction'];s=r['step_instruction'] or '';history=hist(seq,j)
  if e in seen or im['sha256'] in images:continue
  text=ax[e,r['step_id'],im['sha256']]
  val=match(v)
  if group=='T1':
   # Determiners and politeness words outside the value span only.
   def edit(t):
    a=val.sub('',t)
    for m in re.finditer(r'\b(please|the|a|an)\s+',t,re.I):
     c=t[:m.start()]+t[m.end():]
     if val.search(c) and norm(v) not in norm(a):return a,c
   pair=edit(g);step_pair=edit(s)
   if not pair:continue
   if not step_pair:continue
   if norm(v) in norm(step_pair[0]):continue
   variants=[('intact',g,s),('removed',pair[0],step_pair[0]),('control',pair[1],step_pair[1])]
   donor=None
  else:
   if not text or norm(v) not in text or norm(v) in norm(s):continue
   donor=next((w for other,_,w in sorted(options['T2'],key=lambda x: (-len(set(re.findall(r'[a-z]+',s.lower())) & set(re.findall(r'[a-z]+',x[0][x[1]]['step_instruction'].lower()))),abs(len(x[2])-len(v)))) if other[0]['episode_id']!=e and kind(w)==kind(v) and norm(v) not in norm(w) and norm(w) not in norm(g+' '+s+' '+text+' '+json.dumps(history,ensure_ascii=False))),None)
   if not donor:continue
   variants=[('intact',g,s),('swap',val.sub(lambda m:donor,g),s)]
  assert sha((root/im['path']).read_bytes())==im['sha256']
  key=sha(r['source_id'].encode())[:16]
  seen.add(e);images.add(im['sha256'])
  for label,goal,step in variants:
   if label=='removed':assert norm(v) not in norm(goal+' '+step+' '+json.dumps(history,ensure_ascii=False))
   if label=='swap':assert match(donor).search(goal) and not val.search(goal) and history[-1]['text'].strip()==v
   cases.append(dict(key=key,variant=label,goal=goal,step_instruction=step,history=history,screenshot=im['path'],screenshot_sha256=im['sha256']))
  answers.append(dict(key=key,group=group,episode=e,source=r['source_id'],value=v,donor=donor,target=target(r),control_changes_step=group=='T1' and step_pair[1]!=s))
  if sum(a['group']==group for a in answers)==300:break
 print('selected',collections.Counter(a['group'] for a in answers))
if len(answers)!=600:sys.exit('insufficient eligible cases')
checkpoints={}
for condition in ['screen','goal_history','step','mix50','lowlevel']:
 for seed in range(20261125,20261128):
  run=(rr/('lora' if condition in ['screen','goal_history','step'] else 'stage3/dose_response')/'runs'/f'{condition}_seed{seed}')
  cp=run/'checkpoint-02000'
  assert json.load(open(run/'result.json'))['completed']
  manifest=json.load(open(cp/'manifest.json'))
  for n,h in manifest['files'].items():assert sha((cp/n).read_bytes())==h
  checkpoints[str(cp.relative_to(root))]=manifest['files']['adapter_model.safetensors']
print('verified',len(checkpoints),'adapters')
out=Path('stage_a_v2');out.mkdir(exist_ok=True)
digests={}
for name,data in [('cases',cases),('key',answers)]:
 blob=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in data).encode()
 (out/(name+'.jsonl')).open('xb').write(blob);digests[name]=sha(blob)
(out/'manifest.json').open('x').write(json.dumps(dict(seed=2027,split='train',design=sha(Path('math_discovery/FORMULA_DISCOVERY_REPORT.md').read_bytes()),files=digests,adapters=checkpoints,native=['I0','I2','I3','I3','I4'],counts=dict(prompts=len(cases),episodes=len(seen),step_control_edits=sum(r['control_changes_step'] for r in answers))),indent=2))

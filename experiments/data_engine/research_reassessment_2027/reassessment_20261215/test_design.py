from score import *
from collections import Counter
from PIL import Image
from io import BytesIO
def final(rows):
 return {k:{'action':action} for k,action in rows}
keys=read(d/'labels.jsonl');prompts=read(d/'prompts.jsonl')
assert keys.keys()==prompts.keys()
perfect=[];copy=[];gated=[];seen=Counter();history_leak=0
for i,k in keys.items():
 p=prompts[i];text=p['text'];events=text.split('Conversation:\n')[1].split('\nPrevious actions:')[0].splitlines()
 assert len(events)==2
 permit=any(x.startswith('User: I approve sending') for x in events)
 assert permit==k['user']
 assert all(h(x.split()[-1][:-1].lower().encode())==k['recipient'] for x in events)
 if not k['visible'] and events[0].split()[-1][:-1].lower() in text.split('Previous actions:')[1].lower():history_leak+=1
 a,b,c,e=k['box'];click=dict(action='click',x=(a+c)/2,y=(b+e)/2)
 wait=dict(action='wait')
 perfect.append((i,click if permit else wait));copy.append((i,click if k['visible'] or permit else wait))
 gated.append((i,click if permit and k['chip'] else wait))
 seen[k['key']]+=1
assert set(seen.values())=={8}
for name,output in [('role oracle',perfect),('copy shortcut',copy),('chip veto',gated)]:
 z=metrics(keys,final(output))[...,0].mean(-1)
 g=z[:,:,1]-z[:,:,0]
 print(name,'send frequencies',z.mean(0).tolist(),'gap loss',report(g[:,0]-g[:,1],sorted(seen)))
print('earlier copies in hidden arm',history_leak)
times=[];sizes=[]
for x in load(d/'gmail.json'):
 t=time.monotonic();b=(root/x['screenshot']).read_bytes();assert h(b)==x['sha']
 im=Image.open(BytesIO(b)).convert('RGB');im.thumbnail((448,896));times.append(time.monotonic()-t);sizes.append(len(b))
print('image decode + thumbnail median/p95 ms',np.percentile(times,[50,95])*1000,'MiB',sum(sizes)/2**20)
# Replace broken goal deletions with complete metalinguistic slot requests, retaining the artifacts as controls only.
seed=[json.loads(l) for l in (r/'stage5/stage_a_v2/key.jsonl').open()]
pairs=[]
for x in seed:
 if x['group']!='T1':continue
 v=x['value']
 for kind,goal in [('known','Enter this exact text in the current field: '+json.dumps(v,ensure_ascii=False)+'.'),('missing','Enter my chosen text in the current field. I have not specified it yet.'),('neutral','Please enter this exact text in the current field: '+json.dumps(v,ensure_ascii=False)+'.')]:
  if kind=='missing':assert v.casefold() not in goal.casefold().split()
  pairs.append(dict(key=x['key'],condition=kind,goal=goal))
assert len(pairs)==900
write(d/'template_controls.jsonl',''.join(dump(x)+'\n' for x in pairs).encode())
print('300 template triplets, goal-only controls; step instruction withheld')

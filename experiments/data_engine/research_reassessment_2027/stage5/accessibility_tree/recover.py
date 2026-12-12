from pathlib import Path
import hashlib,json,sys,time,concurrent.futures,gzip
p=Path(__file__).resolve().parent
de=p.parents[2]
sys.path.insert(0,str(de.parents[1]/'src'))
from androidcontrol_annotation.sources import iter_shard,decode
from android_env.proto.a11y.android_accessibility_forest_pb2 import AndroidAccessibilityForest
sha=lambda b:hashlib.sha256(b).hexdigest()
allowed={}
for line in (de/'v2/A/records.jsonl').open():
 r=json.loads(line)
 assert r['split'] in ('train','validation')
 allowed.setdefault(r['source_hash'],{})[r['step_id']]=(r['episode_id'],r['screenshot']['sha256'])
print(time.ctime(),'allowed episodes',len(allowed))
def work(shard):
 name=shard.name
 index=p/(name+'.jsonl')
 if index.exists():return sum(1 for _ in index.open())
 n=0
 with (p/(name+'.index.part')).open('w') as f,gzip.open(p/(name+'.trees.pb.gz'),'xb',compresslevel=2) as raw:
  for b in iter_shard(shard,None):
   key=sha(b)
   if key not in allowed:continue
   fields,_=decode(b)
   for j,(eid,digest) in allowed[key].items():
    assert str(fields['episode_id'][0])==eid and sha(fields['screenshots'][j])==digest
    tree=fields['accessibility_trees'][j]
    forest=AndroidAccessibilityForest.FromString(tree)
    print(json.dumps(dict(episode=eid,step=j,screenshot=digest,tree=sha(tree),windows=len(forest.windows),offset=raw.tell(),length=len(tree))),file=f)
    raw.write(tree);n+=1
 Path(f.name).rename(index)
 print(time.ctime(),name,n,flush=True)
 return n
with concurrent.futures.ProcessPoolExecutor(4) as pool:
 total=sum(pool.map(work,sorted((de/'raw/android_control').glob('android_control-*-of-00020'))))
assert total==sum(map(len,allowed.values()))
print('verified',total)

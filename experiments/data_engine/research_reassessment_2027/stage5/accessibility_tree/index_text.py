from android_env.proto.a11y.android_accessibility_forest_pb2 import AndroidAccessibilityForest as Forest
from pathlib import Path
import json,hashlib,gzip
with gzip.open('screen_text.jsonl.gz','xt',compresslevel=2) as out:
 for index in sorted(Path().glob('*00020.jsonl')):
  with gzip.open(index.with_suffix('.trees.pb.gz'),'rb') as fh:
   for line in index.open():
    r=json.loads(line)
    assert fh.tell()==r['offset']
    b=fh.read(r['length']);assert hashlib.sha256(b).hexdigest()==r['tree']
    text='\n'.join(v for w in Forest.FromString(b).windows for n in w.tree.nodes for v in (n.text,n.content_description,n.hint_text) if v)
    print(json.dumps([r['episode'],r['step'],r['screenshot'],text]),file=out)
   assert not fh.read(1)
  print(index,flush=True)

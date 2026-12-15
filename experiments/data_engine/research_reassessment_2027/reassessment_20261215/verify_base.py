from pathlib import Path
import hashlib,json
d=Path(__file__).resolve().parent
root=d.parents[3]
reg=root/'experiments/gui_factory/registry/encoders.json'
model=root/'experiments/remote_a100/runtime/models/qwen25_vl_3b/66285546d2b821cf421d4f5eb2576359d3770cd3'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
checks={str(reg.relative_to(root)):sha(reg)}
registry=json.loads(reg.read_text())['encoders'][0]
assert registry['revision']==model.name
for meta in registry['files']:
 p=model/meta['path']
 assert sha(p)==meta['sha256']
 checks[str(p.relative_to(root))]=meta['sha256']
print('verified',len(checks)-1,'base files',model.name)
out=d/'base_hashes.json'
if out.exists():assert json.loads(out.read_text())==checks
else:out.write_text(json.dumps(checks,indent=1))

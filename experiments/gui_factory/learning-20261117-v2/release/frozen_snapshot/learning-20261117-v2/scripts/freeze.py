import hashlib,json,pathlib,subprocess
p=pathlib.Path(__file__).resolve().parents[1]
files=[*p.glob('scripts/*.py'),*p.glob('scripts/*.sh'),p/'protocol.md',p/'protocol_amendment.md',p/'dependency_manifest.json',*p.glob('data/eligible_*.jsonl'),p/'data/eligibility.json',*p.parent.glob('resource_manager/*.py')]
m={'code_revision':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'files':{str(f.relative_to(p.parent)):hashlib.file_digest(f.open('rb'),'sha256').hexdigest() for f in files},'base_source_files_dirty_or_untracked':True,'purpose':'exact code hashes authoritative in addition to Git HEAD'}
f=p/'frozen_inputs.json'
with f.open('x') as out:json.dump(m,out,indent=2)
f.chmod(0o444)
for f in p.glob('data/eligible_*.jsonl'):f.chmod(0o444)
print('Frozen',len(files),'code/protocol/input artifacts',flush=True)

for name in ['data/eligibility.json','data/download_manifest.json','data/acquisition_summary.json','protocol.md']:(p/name).chmod(0o444)

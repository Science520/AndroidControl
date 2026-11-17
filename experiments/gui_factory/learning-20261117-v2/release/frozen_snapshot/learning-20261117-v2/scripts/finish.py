import hashlib,json,pathlib
p=pathlib.Path(__file__).resolve().parents[1]
for mode in ['smoke','b1']:
 assert json.loads((p/f'runs/{mode}/result.json').read_text())['completed']
 assert json.loads((p/f'leases/{mode}-v1/restoration_report.json').read_text())['verified']
files=[f for folder in ['runs','leases'] for f in (p/folder).rglob('*') if f.is_file() and f.name not in ['watchdog.log','exit_trap.log']]
manifest={'kind':'bounded-b1-completion','files':[{'path':str(f.relative_to(p)),'sha256':hashlib.file_digest(f.open('rb'),'sha256').hexdigest(),'bytes':f.stat().st_size} for f in files]}
(p/'completion_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('Completed smoke/B1 and verified idle-resource restoration',flush=True)

import subprocess,sys
subprocess.run([sys.executable,str(p/'scripts/write_reports.py')],check=True)

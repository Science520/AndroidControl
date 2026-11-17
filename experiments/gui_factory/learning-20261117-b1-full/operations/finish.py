import json,pathlib,hashlib,collections
P=pathlib.Path(__file__).resolve().parents[1]
r=json.loads((P/'runs/b1/result.json').read_text());assert r['completed'] and r['optimizer_steps']==359 and r['image_exposures']==1434
assert json.loads((P/'leases/b1-full-v3/restoration_report.json').read_text())['verified']
ex=[json.loads(l) for l in (P/'runs/b1/exposures.jsonl').read_text().splitlines()];assert set(collections.Counter(x['source_id'] for x in ex).values())=={3};assert len(ex)==1434
files=[p for p in P.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name not in ['completion_manifest.json','watchdog.log','exit_trap.log']]
m={'kind':'full-three-pass-b1','files':[{'path':str(p.relative_to(P)),'bytes':p.stat().st_size,'sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest()} for p in files]};(P/'completion_manifest.json').write_text(json.dumps(m,indent=2));print('Three-pass B1 completed, exact source exposure3x and GPU restoration verified',flush=True)

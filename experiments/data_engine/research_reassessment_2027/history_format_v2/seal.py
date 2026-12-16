"""One immutable version manifest. Do not overwrite a prior run."""
from v2 import *
def main():
    import cycle,deliver,decode,lease_review,analysis_v2,replay
    assert subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()=='354f9f0466e536c373ee37c221a8f19c2a6b37fe'
    assert read(P/'status.json')['state']=='PREPARING'
    assert not (P/'go.json').exists() and read(F/'tests.json')['pass']
    assert read(F/'tests.json')['tests']==digest(F/'tests.py')
    assert (P/'initial.done').read_text().strip()=='passed'
    assert read(P/'control/start.json')['deadline_unix']>time.time() and not (P/'STOP_AFTER_PHASE').exists()
    files=[f for f in F.iterdir() if f.is_file() and f.name not in ('CHECKPOINT.md','DECISIONS.jsonl','RELATED.md')]
    files+=[f for f in P.iterdir() if f.suffix in ('.cases','.gold','.req','.bound','.mask','.spec')]
    files+=[P/'control'/f for f in ('launcher.py','request.md','start.json')]
    files+=[P/'ordered.json',P/'initial.json',MAN,PRE,D0/'snapshot.py',H/'protocol.py',H/'experiment.py',H/'replicate.py']
    files+=[f for f in ARCH.iterdir() if f.is_file()]
    assert all(not (J/z).exists() for z in ['B3','B9'])
    check_old()
    for k,h in get(OLD/'base_hashes.json').items():record(ROOT/k,h)
    for s in SEEDS:
        for a in ('adapter_config.json','adapter_model.safetensors'):
            f=CP(s)/a;record(f,get(H/'audit_inputs.json')[str(f.relative_to(ROOT))]);files.append(f)
    manifest=F/'freeze-v2.json'
    put(manifest,{str(f.relative_to(ROOT)):digest(f) for f in sorted(files)},True)
    assert read(P/'status.json')['holders_ok']
    put(P/'go.json',dict(manifest=manifest.name,digest=digest(manifest)),True)
    log('sealed',len(files),digest(manifest))
if __name__=='__main__':main()

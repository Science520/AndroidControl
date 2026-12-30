from core import *
import importlib.metadata as md, subprocess,csv
def provenance():
    import score9,independent9,corrections9,render9,grammar9,stats
    assert stats.independent is score9.independent
    files={}
    for mod in list(sys.modules.values()):
        f=getattr(mod,'__file__',None)
        if f and Path(f).is_relative_to(A) and not Path(f).is_relative_to(B) and not 'site-packages' in f:
            files[str(Path(f).relative_to(A))]=digest(f)
    for f in ['reproduction/replay.py','BHE_Revision_Source.zip','BHE_Grammar_Codex_Prompt.md','reproduction/qwen-environment.txt','reproduction/analysis-environment.txt']:
        files[f]=digest(A/f)
    for f in ['bootstrap9.py','decision9.json','family_e_counts.csv','family_g_counts.csv','family_t_counts.csv','family_t_decision.json','family_g_decision.json','family_e_decision.json','counts9_b.csv','analysis9.py','manifest9.json','grammar9.py','score9.py','score4.py','independent9.py','corrections9.py','parse9.py','worker9.py','render9.py','inputs9.py','common4.py','run9.py','LOCK9.md','protocol9.md','paper/supplement.tex']:
        files[str((V/f).relative_to(A))]=digest(V/f)
    manifest=read(V/'manifest9.json')
    assert all(v==digest(V/k) for k,v in manifest.items() if k.endswith('.py'))
    log('verified read-only modules',len(files))
    pairs=[]
    for s in SEEDS:
        for a in 'SZ':
            cp=adapter(s,a)
            meta=read(cp.parents[1]/'launch.json')
            task=meta['tasks'][cp.parent.name]
            for x in ['worker9.py','manifest9.json','private/b.eval','grammar9.py','render9.py']:
                assert meta['hashes'][x]==digest(V/x)
            parent=A/task['fork']
            for f in ['adapter_model.safetensors','manifest.json']:
                f=parent/f
                files[str(f.relative_to(A))]=digest(f)
                assert meta['hashes'][str(f.relative_to(V))]==digest(f)
            pairs.append((s,a))
    for folder in ['Q2','b.eval']:
        assert (Q/folder).exists()
    totals=list(csv.DictReader((V/'counts9_b.csv').open()))
    inv=list(csv.DictReader((A/'reproduction/adapter-inventory.csv').open()))
    assert len([r for r in inv if 'history_acl_v9/private/bc' in r['directory'] and (int(r['seed']),r['arm']) in pairs and r['directory'].endswith('/3000')])==16
    tracked=subprocess.check_output(['git','diff','HEAD','--name-only','--',V],cwd=A,text=True)
    assert not tracked
    log('checked full inventory, counts and launch bindings',len(inv),len(totals),len(pairs))
    put(D/'additional_sources.json',files)
    put(O/'provenance.json',dict(sources_sha256=digest(D/'additional_sources.json'),sources=len(files),launch_checks=len(pairs),manifest_entries=len(manifest),inventory=len(inv),counts=len(totals),replay=(P/'replay.log').read_text().splitlines(),module_hashes={k:v for k,v in files.items() if '/private/' not in k},v9_diff_empty=True))
if __name__=='__main__':provenance()

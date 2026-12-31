"""Transfer non-linkable numerical tables into the study directory. No site paths exported."""
from study import *
import pandas as pd,numpy as np,shutil
def disclosure(src):
    if src.name!='all_observed.csv':return src.read_text()
    import csv,io
    buf=io.StringIO()
    with src.open() as f:
        r=csv.DictReader(f)
        out=csv.DictWriter(buf,fieldnames=r.fieldnames,lineterminator='\n')
        out.writeheader()
        for row in r:
            if int(row['n'])<10:
                for name in r.fieldnames[6:-1]:row[name]=''
            out.writerow(row)
    return buf.getvalue()

def build():
    root=Path(os.environ['SNAPSHOT']);out=Path(os.environ['OUTPUT_DIR'])
    paths='all_observed anchor_drift changes contrasts corrections coverage determinism exclusion_reasons exposure_audit factorial_cells failures focal format_lengths input_identity model_inventory overlap pairs per_seed runtime schema_effects selection sensitivity spelling_errors subgroups subsets summary transitions'.split()
    for name in paths:
        file=name+'.csv'
        src=out/file
        put(O/file,disclosure(src))
    put(O/'elapsed.json',read(out/'elapsed.json'))
    info=read(root/'observed')
    put(O/'snapshot.json',dict(utc=info['date'],run=RUN,commitment=info['seal'],shards=info['shards'],observed=info['n'],planned=239784,missing=239784-info['n'],reused=35296,
       status='partial' if info['n']!=239784 else 'offline complete',online='unavailable'))
    with np.load(out/'percentiles.npz',allow_pickle=False) as bank:
        np.savez_compressed(O/'percentiles.npz',**{k:np.round(bank[k],10) for k in bank.files})
if __name__=='__main__':build()

"""One row per cited data row or scalar JSON pointer. Relative paths only."""
import csv,json,hashlib,sys,io
from pathlib import Path
D=Path(__file__).resolve().parent
dest=D/'LEDGER.csv'
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def program(f):
    if f.stem=='technical':return 'python technical.py'
    if f.stem=='ablation_bootstrap':return 'python repeat_intervals.py and python quantiles.py'
    c=f.name.split('_')[0]
    if c in ('C','A'):return 'bash offline.sh 3 rescore.py C A && python analysis3.py archive'
    if c in ('M','P1','P2') and 'tokens' not in f.name:return 'python inference.py '+c
    if f.stem.endswith('tokens'):return 'bash offline.sh 3 prepare.py '+c
    if c in ('E','G','O') or f.stem in ('matched','verdict'):return 'bash offline.sh 3 score_generated.py {E,O,G} individually, python analysis3.py all'
    if f.stem in ('development9','policies','design_record'):return 'python artifacts.py'
    if f.stem=='precision':return 'python decision2.py (prospective only, see README)'
    if f.stem=='selection':return 'python rebuild.py'
    if f.stem in ('exposure','odyssey'):return 'python inventory.py'
    if f.stem=='paper_check':return 'python inspect_paper.py --strict'
    if f.stem=='tests':return 'python tests.py'
    if f.stem=='final':return 'python finalize.py (live close only)'
    if f.stem=='coverage':return 'python finalize.py (live close only)'
    if f.stem in ('cost','costs','handoffs'):return 'python costs.py (live verification)'
    return 'see README.md'
def units(p):
    if p.stem=='ablation_bootstrap':return 'signed policy-pair counts and draw multiplicities'
    if p.stem.endswith('paired') or p.stem.endswith('arms') or p.stem.endswith('transitions'):return 'policy × episode counts'
    if p.stem.endswith('mass'):return 'probability, error in nats'
    if p.stem in ('cost','costs','handoffs','coverage','final'):return 'counts, seconds, hours, MiB or percent as named'
    if p.stem=='policies':return 'proportions and counts'
    if p.stem=='precision':return 'pp for Y, nats for delta, episode counts'
    if p.stem.endswith('review'):return 'nats, off-path probability, counts'
    if p.stem.endswith('tokens'):return 'token counts, episode counts'
    if p.stem=='design_record':return 'counts and design constants per field'
    if p.stem=='paper_check':return 'pages, citations or issues'
    if p.stem=='verdict':return 'pp or policy counts'
    return 'counts or named fields'
def title(f):
    if 'transitions' in f.name:return 'Figure 2 and error transitions'
    if 'effects' in f.name or f.stem=='matched':return 'Figure 1, primary test, policy and repetition tables'
    if 'probe' in f.name or 'mass' in f.name or 'review' in f.name:return 'Continuation contrasts, Figure 3 design and diagnostics'
    if f.stem in ('cost','costs','handoffs','coverage','final'):return 'Compute and restoration'
    if f.stem=='development9':return 'Failed 9B interface'
    if f.stem.endswith('paired') or f.stem.endswith('arms') or f.stem=='C_replay':return 'Validity accounting and strict transitions'
    return 'Design, data, precision or quality control'
def walk(v,k=''):
    if type(v) is dict:
        for a,b in v.items():yield from walk(b,k+'/'+a)
    elif type(v) is list:
        for i,b in enumerate(v):yield from walk(b,k+'/'+str(i))
    elif type(v) in (bool,int,float):yield k,v
def ledger():
    out=io.StringIO();w=csv.writer(out,lineterminator='\n')
    w.writerow(['claim','artifact','sha256','CSV_line_or_JSON_pointer','row_key_or_value','unit','command_from_study_dir_see_README'])
    for f in sorted(D.iterdir()):
        if f.name in ('LEDGER.csv','PRIOR_ART.csv','new_search.csv','pilot_freeze.json','confirmation_freeze.json') or f.suffix not in ('.json','.csv'):continue
        h=hashfile(f)
        if f.suffix=='.json':
            for k,v in walk(json.loads(f.read_bytes())):w.writerow([title(f),f.name,h,k,v,units(f),program(f)])
        else:
            with f.open() as fp:
                reader=csv.DictReader(fp)
                for r in reader:
                    key='|'.join(r[k] for k in ('cohort','phase','policy','name','arm','before','after','source','dest','comparison','query','group','metric','gpu','job') if k in r)
                    w.writerow([title(f),f.name,h,reader.line_num,key,r.get('unit',units(f)),program(f)])
    dest.write_text(out.getvalue())
    print('ledger verified tables and fields',len(out.getvalue().splitlines())-1)
if __name__=='__main__':ledger()

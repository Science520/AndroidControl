"""Compare aggregate reproductions against the review, preserving both filter definitions."""
from pathlib import Path
import csv,statistics
W=Path(__file__).resolve().parent
def read(name):
    with (W/name).open() as f:return list(csv.DictReader(f))
def agrees(row,keys,ref,tol=.00500001):
    return all(abs(float(row[k])-v)<=tol for k,v in zip(keys,ref,strict=True))
d={x['contrast']:x for x in read('corrections9.csv')}
cols=['pp','lo','hi']
for a,expected in {
    'mixed_all':(-6.18,-7.45,-4.91),'mixed_no_type':(-.21,-1.59,1.18),
    'complete_all':(-2.21,-3.66,-.76),'complete_no_type':(4.30,2.58,6.02)
}.items():assert agrees(d['grammar_minus_'+a],cols,expected)
counts=read('filter_counts9.csv')
assert len(counts)==40
unfiltered=[(1.05,-.12,2.22),(.91,.01,1.81),(.81,-.24,1.86),(-.35,-1.50,.80)]
for c,ref in enumerate([(46.42,62.70,1.05,-.12,2.22),(40.53,62.70,.91,.01,1.81),
                         (48.67,62.84,.84,-.24,1.92),(53.26,62.81,0,-1.22,1.22)],6):
    assert agrees(d[f'Q{c}_filtered_Full_minus_raw_Full'],['right_pct','left_pct'],ref[:2])
    assert agrees(d[f'Q{c}_filtered_Both_minus_filtered_Full'],cols,ref[2:])
    assert agrees(d[f'Q{c}_raw_Both_minus_filtered_Full'],cols,unfiltered[c-6])
    rows=[r for r in counts if r['cell']==f'Q{c}']
    assert len(rows)==10 and {int(r['seed']) for r in rows}==set(range(5106,5116))
    assert all(int(r['n'])==285 and all(0<=int(r[a+'_raw'])<=int(r[a+'_filtered'])<=285
               for a in ('both','complete')) for r in rows)
    assert sum(int(r['both_filtered'])-int(r['both_raw']) for r in rows)==[0,0,1,10][c-6]
    for mode in ['raw','filtered']:
        changes=[100*(int(r['both_'+mode])-int(r['complete_filtered']))/285 for r in rows]
        avg=statistics.mean(changes)
        half=2.2621571628540993*statistics.stdev(changes)/10**.5
        assert agrees(d[f'Q{c}_{mode}_Both_minus_filtered_Full'],cols,(avg,avg-half,avg+half),1e-9)
for x in read('ratios9.csv'):
    assert agrees(x,['ratio','lo','hi'],dict(M=(.48,.34,.64),extra=(.59,.54,.65))[x['metric']])
e=read('exposures9.csv')
for arm,ref in dict(mixed=dict(changed=2327.7,deleted=1540.2),insertion=dict(inserted=1595.2),
                     both=dict(deleted=502.3,inserted=512,conflict=550.9),
                     sham=dict(changed=2416.8,spacing=2416.8,order=2067.8,moved=1932.2)).items():
    rows=[x for x in e if x['arm']==arm]
    assert len(rows)==10 and {int(x['seed']) for x in rows}==set(range(5106,5116))
    for name,n in ref.items():assert statistics.mean(int(x[name])for x in rows)==n
print('Reproduced grammar, filtered Full, dual-filter comparison, exposure means and ratios.')
print('Both definitions verified independently from paired counts. Changes for Q6-Q9: 0, 0, 1, 10.')

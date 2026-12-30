"""Compare free-decoder revisions after production, without rerunning predictions."""
from core import *
import csv,io
from collections import Counter,defaultdict
def main():
    assert read(O/'scoring.json')['scored']==digest(D/'scored.jsonl')
    old={(x['seed'],x['arm'],x['cell'],x['i']):x for x in map(json.loads,(D/'reference_F.jsonl').open())}
    by=defaultdict(Counter)
    evals=read(Q/'b.eval')
    matched=dict(subset('production'))
    widths={}
    selected=list(matched)
    for pos,j in enumerate(selected):
        group=selected[pos//8*8:pos//8*8+8]
        before=list(range(j//8*8,j//8*8+8))
        assert before!=group
        x=evals[j]
        widths[x['cell'],x['i']]=max(len(evals[k]['ids']) for k in group)!=max(len(evals[k]['ids']) for k in before)
    for r in map(json.loads,(D/'scored.jsonl').open()):
        if r['mode']!='F':continue
        s,a,c,i=r['seed'],r['arm'],r['cell'],r['i']
        z=old.pop((s,a,c,i));ch=int(not r['same_text'])
        assert ch==int(not r['same_ids'])
        by[('T' if c in FAM['T'] else 'X')+a,widths[c,i]].update(n=1,changed=ch,changed_declaration=int(z['decl']!=r['decl']),
             same_tap_declaration_changed=int(ch and z['decl']==r['decl'] and r['decl'] in ('click','long_press')),
             validity_changed=int(z['I']!=r['I']),lost_Y=int(z['Y']>r['Y']),gained_Y=int(z['Y']<r['Y']))
    assert not old
    out=io.StringIO()
    w=csv.DictWriter(out,fieldnames=['family_arm','changed_width']+list(next(iter(by.values()))),lineterminator='\n')
    w.writeheader()
    for (family_arm,changed_width),values in sorted(by.items()):w.writerow(dict(family_arm=family_arm,changed_width=changed_width,**values))
    put(O/'drift_outcomes.csv',out.getvalue());print(out.getvalue())
    print('total',sum(by.values(),Counter()))
if __name__=='__main__':main()

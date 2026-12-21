"""Post-B comparison against the same full-history adapter before applying constraints."""
from analyze8 import *
v=pd.read_csv(J/'counts.csv')
b=pd.read_csv(W/'B_counts.csv')
def group(d):
    g=d.groupby('seed')[['n','I','M','extra','Y','A','wait']].sum()
    assert len(g)==10 and (g.n==1108).all()
    return g
cells=['Teeb','Tkeb','Teep','Tkep']
a=v[(v.phase=='train')&(v.panel=='R')&v.cell.isin(cells)]
full=group(a[a.arm=='complete'])
rows=[]
for name,d in [('Full',full),('Grammar',group(b[b.cell.str.startswith('g')])),('List',group(b[b.cell.str.startswith('l')])),('Mix',group(a[a.arm=='mixed']))]:
    for k in full.columns[1:]:
        rows.append(dict(method=name,metric=k,count=d[k].sum(),n=d.n.sum(),rate=d[k].sum()/d.n.sum(),**paired((d[k]-full[k])/1108)))
save('B_exploratory.csv',rows)

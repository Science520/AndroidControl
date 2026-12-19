"""Build a vector figure from aggregate files only."""
import csv
from pathlib import Path
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
P=Path(__file__).resolve().parent
def read(name):
    with (P.parent/('s_'+name+'.csv')).open() as f:
        return list(csv.DictReader(f))
ss=[r for r in read('seed') if r['measure']=='K_same']
v=next(r for r in read('estimates') if r['measure']=='K_same' and r['arm']=='delta')
rates=read('rates')
def rate(arm,key):
    rows=[r for r in rates if r['arm']==arm and r['cell']==key]
    assert len(rows)==10
    return 100*sum(int(r['M']) for r in rows)/sum(int(r['n']) for r in rows)
mpl.rcParams.update({'font.size':8.4,'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False,
                     'axes.spines.left':False,'axes.spines.bottom':False,'axes.titleweight':'bold',
                     'text.color':'#1C2B39','xtick.color':'#314554','ytick.color':'#314554',
                     'axes.labelcolor':'#1C2B39','axes.titlesize':9.3,'axes.labelsize':8.5})
fig,(a,b)=plt.subplots(1,2,figsize=(6.25,2.8),gridspec_kw={'width_ratios':[1,1.15]})
blue='#126C78'
red='#AE4A18'
for ax in (a,b):
    ax.tick_params(length=0,pad=3)
    ax.grid(axis='x',color='#DFE4E8',lw=.6)
    ax.set_axisbelow(True)
a.set_title('A   Omissions with type-only history',loc='left',pad=9)
for i,(arm,title) in enumerate([('fixed','Fixed'),('all_four','All four')]):
    for j,(name,p,q) in enumerate([('action','Taa','Tka'),('kind','Tkk','Tak')]):
        y=3.5-i*2.45-j
        x1,x2=rate(arm,p),rate(arm,q)
        a.plot([x2,x1],[y,y],color='#9CABB5',lw=1.8)
        a.scatter([x2],[y],color=blue,s=22,marker='o',zorder=5)
        a.scatter([x1],[y],color=red,s=23,marker='s',zorder=5)
        a.text(x2-1.1,y,f'{x2:.1f}',va='center',ha='right',size=7.3)
        a.text(x1+1.1,y,f'{x1:.1f}',va='center',size=7.3)
a.set(ylim=(-1.35,4.15),xlim=(2,30),xticks=[5,10,15,20,25],yticks=[3.5,2.5,1.05,.05],
      yticklabels=['Fixed · action','Fixed · kind','All four · action','All four · kind'],xlabel='Missing required fields (%)')
for x,marker,c,t in [(3,'o',blue,'Different keys'),(18,'s',red,'Same key')]:
    a.scatter(x,-1,marker=marker,color=c,s=20)
    a.text(x+1.15,-1,t,va='center',size=7.5)
b.set_title('B   Change in same-action contrast',loc='left',pad=9)
b.axvline(0,color='#77858E',lw=.85)
for i,r in enumerate(ss):
    d=float(r['delta'])
    y=10-i
    b.hlines(y,min(d,0),max(d,0),color='#95AFB4',lw=1.1)
    b.scatter(d,y,color=blue,s=14,zorder=4)
b.plot([float(v['t_lo']),float(v['t_hi'])],[-.36,-.36],lw=1.8,color=red)
b.scatter(float(v['pp']),-.36,marker='D',color=red,s=20,zorder=4)
b.set(xlim=(-4.6,8.6),ylim=(-1.12,10.75),xticks=np.arange(-4,9,2),
      yticks=list(range(10,0,-1))+[-.36],yticklabels=[r['seed'] for r in ss]+['Mean'],
      xlabel='All four minus fixed (percentage points)')
b.tick_params(axis='y',labelsize=7.4)
fig.subplots_adjust(left=.145,right=.98,top=.88,bottom=.18,wspace=.32)
fig.savefig(P/'paired.pdf',bbox_inches='tight',pad_inches=.04,metadata={'CreationDate':None})

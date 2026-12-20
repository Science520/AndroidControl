from pathlib import Path
import csv,numpy as np,matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
z=Path(__file__).resolve().parent
w=z.parent/'history_acl_v5'
def read(path):return list(csv.DictReader(path.open()))
plt.rcParams.update({'font.size':8.7,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#999999','pdf.fonttype':42})
blue,brown='#17516d','#b44623'
fig,aa=plt.subplots(1,2,figsize=(3.32,1.98),sharey=True)
for ax,k,title in zip(aa,'sq',['3B','9B']):
    b=[x for x in read(z/'by_length.csv') if x['family']==k]
    for y,label,color,sym in [('match','Same',brown,'o'),('mismatch','Different',blue,'s')]:
        ax.plot([1,2,3],[100*float(x[y]) for x in b],marker=sym,label=label,color=color,markersize=4,lw=1.6)
    ax.set(ylim=(0,24),xlim=(.8,3.2),xticks=[1,2,3],xlabel='Records',title=title)
    ax.grid(axis='y',alpha=.25)
aa[0].set_ylabel('Omission (%)')
aa[1].legend(frameon=False,fontsize=7.6,loc='upper left',borderpad=0,handlelength=1.3)
fig.tight_layout(pad=.25)
fig.savefig(z/'paper/length.pdf')
fig,aa=plt.subplots(1,2,figsize=(3.32,2.2),sharey=True,gridspec_kw={'width_ratios':[2,1]})
for ax,k,title in zip(aa,'sq',['3B','9B']):
    b=[r for r in read(w/(k+'_seed.csv')) if r['measure']=='K_same']
    x=np.arange(1,len(b)+1);y=np.array([float(r['delta']) for r in b])
    ax.axhline(0,color='#666666',lw=.8)
    for i,v in zip(x,y):
        c=brown if v>0 else blue
        ax.plot([i,i],[0,v],color=c,lw=1.4)
        ax.scatter(i,v,color=c,s=16,zorder=4)
    ax.set(ylim=(-5,14),xticks=x,xlabel='Seed index',title=title,yticks=[-4,0,4,8,12])
    ax.tick_params(axis='x',labelsize=7)
    ax.grid(axis='y',alpha=.25)
aa[0].set_ylabel('Schedule difference (pp)')
fig.tight_layout(pad=.25)
fig.savefig(z/'paper/seed.pdf')

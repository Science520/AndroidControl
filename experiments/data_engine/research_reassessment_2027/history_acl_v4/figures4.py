from pathlib import Path
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
W=Path(__file__).resolve().parent
p=W/'paper'
def table(name):
    with (W/(name+'.csv')).open() as f:return list(csv.DictReader(f))
def fmt(x):return f"{float(x):.2f}"
def save(fig,name):
    fig.savefig(p/(name+'.pdf'),bbox_inches='tight',pad_inches=.035,metadata={'CreationDate':None,'Author':None})
    plt.close(fig)
def forest(rows,labels,name):
    fig,ax=plt.subplots(figsize=(3.24, .29*len(labels)+.55))
    for j,r in enumerate(rows):
        x,l,h=[float(r[k]) for k in ['est','lo','hi']]
        ax.plot([l,h],[j,j],lw=1.7,c='k')
        ax.scatter(x,j,marker='D',s=16,c='k')
        for s,symbol in enumerate(['o','^','s']):
            ax.scatter(float(r['s'+str(s)]),j-.24,s=11,marker=symbol,facecolors='white',edgecolors='.24',lw=.65)
    ax.axvline(0,color='.4',ls='--',lw=.75)
    ax.set_yticks(range(len(labels)),labels)
    ax.set_ylim(len(rows)-.52,-.62)
    ax.tick_params(labelsize=8,length=2,pad=2)
    ax.spines[['top','right','left']].set_visible(False)
    ax.set_xlabel('Percentage points',fontsize=8,labelpad=1)
    save(fig,name)
def historic():
    d={(r['dataset'],r['metric']):r for r in table('archived_effects')}
    rows=[d[g,k] for g in 'EO' for k in ['H-T action','H-T kind','interaction']]
    labels=[g+'  '+l for g in 'EO' for l in [r'$B(a,a)$',r'$B(k,a)$',r'$L(a)$']]
    forest(rows,labels,'archive')
    tex=[r'\begin{figure}[t]\centering\includegraphics[width=.98\linewidth]{archive.pdf}',r'\caption{Archived agreement contrasts. Black diamonds give three-fit means with pointwise 95\% episode intervals. Open circle, triangle and square show the three individual fits.}\label{fig:archive}\end{figure}']
    for j,g in enumerate(['E','O']):
        a,b,l=rows[3*j:3*j+3]
        tex.append(f"On {g}, the estimated contribution fell from {fmt(a['est'])} to {fmt(b['est'])} points. The paired difference was {fmt(l['est'])} [{fmt(l['lo'])}, {fmt(l['hi'])}].")
    tex.append(r'Figure~\ref{fig:archive} shows how much the individual fits vary. The small negative estimate for $B(k,a)$ on O does not establish a reversal.')
    (p/'histtable.tex').write_text('\n'.join(tex))
    flow=table('archived_flows')
    fig,axes=plt.subplots(1,2,figsize=(3.25,1.49))
    for ax,g in zip(axes,'EO'):
        vals={(r['source'],r['dest']):int(r['n']) for r in flow if r['before']=='T' and r['after']=='T_kind' and r['dataset']==g}
        m=np.array([[vals[i,j] for j in 'IWY'] for i in 'IWY'])
        assert m.sum()==(1470 if g=='E' else 900)
        ax.imshow(m,cmap='Greys',vmin=0,vmax=750)
        for (i,j),x in np.ndenumerate(m):ax.text(j,i,str(x),fontsize=8,ha='center',va='center',color='white' if x>340 else 'black')
        ax.set_xticks(range(3),list('IWY'));ax.set_yticks(range(3),list('IWY'))
        ax.tick_params(labelsize=8,length=0,pad=2)
        ax.set_title(g+'    action → kind',fontsize=8,pad=3)
    save(fig,'transitions')
    fig,ax=plt.subplots(figsize=(3.24,1.5))
    for g,sty,col in [('E','-','k'),('O','--','.35')]:
        a=[r for r in table('archived_utility') if r['dataset']==g]
        x,y,l,h=np.array([[float(r[k]) for k in ['cost','est','lo','hi']] for r in a]).T
        ax.plot(x,y,sty,c=col,label=g,lw=1.3)
        ax.fill_between(x,l,h,color=col,alpha=.12)
    ax.axhline(0,c='.3',ls=':',lw=.8);ax.legend(frameon=False,ncol=2,fontsize=8)
    ax.set_ylabel('Change per 100',fontsize=8);ax.set_xlabel(r'Assumed mismatch cost $\lambda$',fontsize=8)
    ax.tick_params(labelsize=8);ax.set_xlim(0,2)
    save(fig,'utility')
if __name__=='__main__':historic()

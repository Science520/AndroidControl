"""Rebuild the three figures with Python and a bundled Times-style font."""
import sys,os
from pathlib import Path
import numpy as np,pandas as pd
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator
ROOT=Path(__file__).resolve().parent
P=ROOT.parent/'bhe_history_transfer_q400/results/20261230T160011Z-c8d4/paper_export'
O=ROOT/'results/20261231T042431Z-1d1f'
BLUE='#35658B';ROSE='#AD5363';DARK='#243647'
COLORS=dict(Y=DARK,I='#6B6276',M=BLUE,E=ROSE,status=ROSE,A='#386C69')
LABEL=dict(Y='Full agreement',I='Invalid',M='Missing fields',E='Surplus fields',status='Status key',A='Operation')
mpl.rcParams.update({'font.family':'STIXGeneral','font.size':9,'xtick.labelsize':7.6,'ytick.labelsize':8.3,'axes.linewidth':.5,
                     'text.color':DARK,'axes.labelcolor':DARK,'xtick.color':DARK,'ytick.color':DARK,'pdf.fonttype':42,
                     'figure.facecolor':'white','savefig.facecolor':'white','axes.edgecolor':'#8A949C'})
def design(name):
    if name=='selection':
        rows=[(run,h,p,{'all':'All 400','named':'Named 41','rest':'Rest 359','tap':'With taps 303','other':'Other taps 262'}[p]) for run in ['V9','GR'] for h in ['Q4','Q7'] for p in ['all','named','rest','tap','other']]
        return P,rows,['M','E','Y'],5,'Archived free decoding   /   Selection by tap eligibility'
    if name=='deletion':
        rows=[('P1',h,p,h) for p in ['named','tap'] for h in (['R','Q4','TJ','TP','N'] if p=='named' else ['R','Q4','TJ','TP'])]
        return O,rows,['M','I','A','Y'],5,'Tap deletion and naming   /   New matched batches'
    assert name=='placement'
    return O,[('P1',h,'all',h) for h in ['R','IN','OUT']],['E','status','A','Y'],3,'Synthetic status placement   /   All 400 episodes'
def data(name):
    root,rows,metrics,split,title=design(name)
    s=pd.read_csv(root/'summary.csv').set_index(['run','decoder','template','arm','pop'])
    seeds=pd.read_csv(root/'per_seed.csv')
    raw=seeds.sort_values('seed').groupby(['run','decoder','template','arm','pop'])
    out=[]
    for i,(run,h,pop,label) in enumerate(rows):
        for m in metrics:
            for a in 'SZ':
                k=run,'F',h,a,pop
                x=s.loc[k]
                y=raw.get_group(k)[m+'_pct'].to_numpy()
                assert len(y)==8 and abs(y.mean()-x[m+'_pct'])<1e-8
                out.append(dict(figure=name,row=i,label=label,run=run,template=h,pop=pop,metric=m,arm=a,n=int(x.n),count=int(x[m]),
                                **{v:x[m+'_'+v] for v in ['pct','lo','hi','blo','bhi']},**{f's{5116+j}':v for j,v in enumerate(y)}))
    return pd.DataFrame(out)
def draw(name,folder):
    root,rows,metrics,split,title=design(name)
    d=data(name)
    folder.mkdir(exist_ok=True,parents=True)
    d.to_csv(folder/(name+'.csv'),index=False,float_format='%.12g',lineterminator='\n')
    n=len(rows)
    height=1.18+.277*n+(.26 if n>5 else .18)*(1+(n-1)//split)
    fig,axes=plt.subplots(1,len(metrics),figsize=(7.04,height))
    fig.subplots_adjust(left=.148,right=.977,bottom=.58/height,top=1-.65/height,wspace=.28)
    fig.text(.016,1-.18/height,title,weight='bold',fontsize=11,va='center')
    pos=np.array([i+.9*(i//split) for i in range(n)])
    for j,(m,ax) in enumerate(zip(metrics,axes)):
        sub=d[d.metric==m]
        color=COLORS[m]
        ax.set_title(chr(65+j)+'   '+LABEL[m]+' (%)',color=color,weight='bold',size=9.3,pad=6)
        ax.set_ylim(pos[-1]+.53,-1.05 if n>3 else -.55)
        x0=min(sub.blo.min(),sub.lo.min());x1=max(sub.bhi.max(),sub.hi.max())
        if m in ['M','E','I','status']:x0=min(0,x0)
        margin=max(.45,(x1-x0)*.065)
        ax.set_xlim(x0-margin,x1+margin)
        ax.xaxis.set_major_locator(MaxNLocator(4,steps=[1,2,2.5,5,10]))
        ax.tick_params(axis='y',length=0,pad=6);ax.tick_params(axis='x',length=2.2,pad=3)
        ax.grid(axis='x',color='#E7EAEC',linewidth=.5)
        ax.set_axisbelow(True)
        if x0<=0:ax.axvline(0,color='#727B84',lw=.65)
        for side in ['top','right','left']:ax.spines[side].set_visible(False)
        ax.set_yticks(pos,[r[3] for r in rows] if j==0 else ['']*n)
        for i in range(0,n,split):
            if i:ax.axhline(pos[i]-1.29,color='#DFE4E6',lw=.55)
            if j==0 and n>3:
                r,h,p,_=rows[i]
                lab=(r+'   '+h) if name=='selection' else ('Named 41' if p=='named' else 'With taps 303')
                ax.text(-.07,pos[i]-.69,lab,ha='right',va='center',transform=ax.get_yaxis_transform(),weight='bold',size=8.3)
        for r in sub.itertuples():
            y=pos[r.row]+(-.165 if r.arm=='S' else .165)
            ax.plot([r.blo,r.bhi],[y,y],color='#8C979E',lw=.85,solid_capstyle='butt')
            ax.vlines([r.blo,r.bhi],y-.052,y+.052,color='#8C979E',lw=.65)
            ax.plot([r.lo,r.hi],[y,y],color=color,lw=1.55,solid_capstyle='butt')
            ax.plot(r.pct,y,marker='o' if r.arm=='S' else 's',ms=4.3 if r.arm=='S' else 3.65,mew=.9,mec=color,mfc='white' if r.arm=='S' else color)
    handles=[Line2D([],[],ls='',marker=mk,color=DARK,mfc=fill,ms=4.2,label=lab) for mk,fill,lab in [('o','white','Sham'),('s',DARK,'BHE')]]
    handles+=[Line2D([],[],color=DARK,lw=1.6,label='95% seed t interval'),Line2D([],[],color='#8C979E',lw=.9,marker='|',label='95% crossed bootstrap')]
    fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,.022/height),frameon=False,ncol=4,fontsize=8.1,handlelength=1.7,columnspacing=1.65)
    fig.savefig(folder/(name+'.pdf'),metadata={'Creator':'Matplotlib','CreationDate':None,'ModDate':None,'Author':None})
    fig.savefig(folder/(name+'.png'),dpi=320,metadata={'Software':'Matplotlib'})
    plt.close(fig)
if __name__=='__main__':
    dest=Path(sys.argv[1])
    for name in (sys.argv[2:] or ['selection','deletion','placement']):draw(name,dest)

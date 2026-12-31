"""Editable ACL figures from public, aggregate-only inputs."""
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parent
O=ROOT/'results'/'20261231T074903Z-c0f1'
NAMES={'q':'Qwen','g':'GLM','e':'Gemma','t':'UI-TARS'}
BLUE='#35658B';ROSE='#AD5363';INK='#1D2731';GRAY='#595F66'
def figure_data(c,name):
    f=(c.block==2)&c.contrast.isin(['L_S','L_Z','L_gap','K_S','K_Z','K_gap']) if name=='forest' else (c.block==3)&(c.metric=='Y')&c.contrast.isin(
        [a+'_'+h for a in 'SZ' for h in ['OO','NO','ON','NN']]+[d+'_'+a for a in 'SZ' for d in ['d_O','d_N']])
    return c.loc[f,'panel model origin contrast episodes pp lo hi cross_lo cross_hi'.split()].reset_index(drop=True)
def draw(name,folder):
    import matplotlib as mpl
    mpl.use('Agg')
    from matplotlib import pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.ticker import MaxNLocator
    mpl.rcParams.update({'font.family':['STIXGeneral'],
        'pdf.fonttype':42,'font.size':9,'axes.linewidth':.55,'text.color':INK,'axes.edgecolor':GRAY,
        'xtick.color':INK,'ytick.color':INK,'axes.labelcolor':INK,'xtick.labelsize':7.4,'ytick.labelsize':8.3})
    c=pd.read_csv(O/'contrasts.csv');z=figure_data(c,name)
    folder.mkdir(exist_ok=True,parents=True)
    z.to_csv(folder/(name+'.csv'),index=False,float_format='%.12g')
    q=z.set_index(['panel','model','contrast'])
    forest=name=='forest'
    fig,axes=plt.subplots(1,2 if forest else 4,figsize=(7.0,3.25 if forest else 4.45))
    fig.subplots_adjust(left=.18 if forest else .19,right=.98,wspace=.18 if forest else .26,bottom=.21 if forest else .16,top=.88)
    pairs=[(p,m) for p in 'AB' for m in 'qget']
    labels=[('A   ' if p=='A' else 'B   ')+NAMES[m]+(' *' if forest and p+m=='Aq' else ' †' if m=='q' else '') for p,m in pairs]
    def dot(ax,y,r,style,color):
        ax.plot([r.cross_lo,r.cross_hi],[y,y],lw=.65,color=color,solid_capstyle='butt')
        ax.plot([r.lo,r.hi],[y,y],lw=1.65,color=color,solid_capstyle='butt')
        ax.plot(r.pp,y,marker=style,markersize=3.7,color=color,mfc='white' if style=='s' else color,mew=.85)
    for col,ax in enumerate(axes):
        ax.set_axisbelow(True)
        ax.grid(axis='x',color='#E0E3E5',lw=.5)
        ax.axhline(3.5,color='#90969C',lw=.6)
        ax.set_ylim(7.64,-.64);ax.set_yticks(range(8),labels if col==0 else ['']*8)
        ax.tick_params(axis='y',length=0,pad=6);ax.tick_params(axis='x',length=2)
        for sp in ['left','right','top']:ax.spines[sp].set_visible(False)
        if forest:
            key=['L','K'][col];color=[BLUE,ROSE][col]
            ax.set_title(['Omission gap  ·  TJ minus TP','Surplus gap  ·  IN minus OUT'][col],fontsize=10,color=color,pad=9)
            for j,(p,m) in enumerate(pairs):
                for sym,k,y in zip(['o','s','D'],['S','Z','gap'],[-.23,0,.23]):
                    dot(ax,j+y,q.loc[p,m,key+'_'+k],sym,INK if k=='gap' else color)
        else:
            ax.set_title(['O output (%)','N output (%)','d O (pp)','d N (pp)'][col],fontsize=9.2,pad=9)
            for j,(p,m) in enumerate(pairs):
                if col<2:
                    # Each row connects a mismatched history (square) to a matched history (circle).
                    for a,offset,color in [('S',-.21,INK),('Z',.21,GRAY)]:
                        u,v=[q.loc[p,m,a+'_'+h] for h in (['NO','OO'] if col==0 else ['ON','NN'])]
                        ax.plot([u.pp,v.pp],[j+offset-.066,j+offset+.066],color=color,lw=.75)
                        dot(ax,j+offset-.066,u,'s',color);dot(ax,j+offset+.066,v,'o',color)
                else:
                    for a,y,color in [('S',-.15,INK),('Z',.15,GRAY)]:
                        dot(ax,j+y,q.loc[p,m,('d_O_' if col==2 else 'd_N_')+a],'o' if a=='S' else 's',color)
        if forest or col>=2:ax.axvline(0,lw=.76,ls='--',color='#73787D',zorder=0)
        ax.xaxis.set_major_locator(MaxNLocator(nbins=5 if forest else 3))
    if not forest:
        for a,b in [(axes[0],axes[1]),(axes[2],axes[3])]:
            lo=min(a.get_xlim()[0],b.get_xlim()[0]);hi=max(a.get_xlim()[1],b.get_xlim()[1])
            for ax in (a,b):ax.set_xlim(lo,hi)
    if forest:
        handles=[Line2D([],[],color=INK,marker=k,ls='none',markersize=4,mfc='white' if k=='s' else INK,label=lab) for k,lab in zip('osD',['Sham','BHE','Sham minus BHE'])]
        fig.legend(handles=handles,ncol=3,frameon=False,loc='lower center',bbox_to_anchor=(.56,.06),fontsize=8.5)
        fig.text(.54,.022,'Percentage points    /    Thick: 95% seed interval    ·    Thin: 95% crossed interval',ha='center',fontsize=8)
    else:
        fig.text(.53,.064,'Means: upper pair Sham, lower pair BHE. Filled = aligned, open = mismatched.',ha='center',fontsize=8)
        fig.text(.53,.022,'Differences: filled = Sham, open = BHE. Thick: 95% seed interval. Thin: 95% crossed interval.',ha='center',fontsize=8)
    for ext in ['pdf','png']:
        meta={'Creator':None,'Producer':None,'CreationDate':None,'ModDate':None} if ext=='pdf' else {'Software':None}
        fig.savefig(folder/(name+'.'+ext),dpi=320,facecolor='white',metadata=meta)
    plt.close(fig)
if __name__=='__main__':
    import sys
    for name in ['forest','schema']:draw(name,Path(sys.argv[1]) if len(sys.argv)>1 else O/'figures')

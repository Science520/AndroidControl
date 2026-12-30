"""Draw all five paired effects on one scale with stacked seed points."""
from core import *
import pandas as pd,numpy as np,math
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from PIL import Image
import fitz

def main():
    names=['d_S','d_Z','D','gap_R','gap_N']
    labels=['Sham, N − R','BHE, N − R','Difference in changes','BHE − Sham, replay','BHE − Sham, named']
    x=pd.read_csv(O/'estimates.csv').set_index('contrast').loc[names]
    raw=pd.read_csv(O/'paired_seeds.csv').set_index('seed').loc[list(SEEDS)]
    v=raw[[k+'_pp' for k in names]].to_numpy()
    assert np.allclose(v.mean(0),x.estimate_pp)
    mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.linewidth':.55,'pdf.fonttype':42,
                         'text.color':'#182a39','axes.labelcolor':'#182a39','xtick.color':'#324554','ytick.color':'#182a39'})
    fig,ax=plt.subplots(figsize=(7.05,3.18),facecolor='white')
    fig.subplots_adjust(left=.252,right=.746,bottom=.19,top=.822)
    pos=np.array([4.15,3.15,2.15,.85,-.15])
    ax.set_ylim(-.62,4.67)
    allvals=np.r_[v.ravel(),x.lo,x.hi,0]
    step=next(k for k in [1,2,2.5,5,10,20,25,50,100] if np.ptp(allvals)/k<=7.5)
    lo=math.floor(allvals.min()/step)*step;hi=math.ceil(allvals.max()/step)*step
    ticks=np.arange(lo,hi+step*.01,step)
    ax.set_xticks(ticks);ax.set_xlim(lo-step*.25,hi+step*.25)
    ax.set_yticks(pos,labels)
    ax.tick_params(axis='both',length=0,pad=5)
    ax.set_xlabel('Full-action agreement (percentage points)',labelpad=5)
    ax.set_axisbelow(True);ax.grid(axis='x',color='#dfe6ea',linewidth=.55)
    ax.axvline(0,color='#637889',lw=.9,ls=(0,(3,2)))
    ax.axhline(1.5,lw=.65,color='#c8d2db',clip_on=False,xmin=-.47,xmax=1.48)
    for sp in ax.spines.values():sp.set_visible(False)
    ink='#164e70';accent='#9b411d';dot='#8c9ca9'
    for i,(key,y) in enumerate(zip(names,pos,strict=True)):
        r=x.loc[key];color=accent if key=='D' else ink
        offsets=np.zeros(8)
        for value in np.unique(v[:,i]):
            group=np.flatnonzero(v[:,i]==value)
            offsets[group]=np.array([.19,-.19,.33,-.33,.47,-.47,.61,-.61])[:len(group)] * (-1 if group[0]%2 else 1)
        assert max(abs(offsets))<.4
        ax.scatter(v[:,i],y+offsets,s=9,fc=dot,ec='white',lw=.23,zorder=2)
        ax.errorbar(r.estimate_pp,y,xerr=[[r.estimate_pp-r.lo],[r.hi-r.estimate_pp]],color=color,fmt='D' if key=='D' else 'o',ms=4.6,lw=1.65,capsize=2.6,capthick=1.1,zorder=3)
        text=f'{r.estimate_pp:+.2f}  [{r.lo:+.2f}, {r.hi:+.2f}]'.replace('-','−')
        ax.text(1.035,y,text,transform=ax.get_yaxis_transform(),ha='left',va='center',size=7.8,color=color,weight='bold' if key=='D' else 'normal')
    ax.get_yticklabels()[2].set_weight('bold');ax.get_yticklabels()[2].set_color(accent)
    fig.text(.012,.932,'Replacing coordinates with tap names',weight='bold',size=10)
    fig.text(.012,.867,'41 episodes  ·  8 paired seeds',size=8)
    fig.text(.39,.867,'R = replay     N = named taps',size=8)
    fig.text(.763,.867,'Mean [95% paired CI]',size=7.6,weight='bold')
    fig.text(.987,.932,'Small dots show individual seeds',ha='right',size=7.7)
    for ext in ['pdf','png']:
        path=O/('effects.'+ext)
        fig.savefig(path,dpi=400,metadata={'CreationDate':None} if ext=='pdf' else None)
        print(path.name,path.stat().st_size,digest(path))
    with Image.open(O/'effects.png') as im:
        print(im.size,im.mode);im.verify()
    with fitz.open(O/'effects.pdf') as doc:
        assert len(doc)==1
        page=doc[0]
        assert all(page.rect.contains(fitz.Rect(*b[:4])) for b in page.get_text('blocks'))
        page.get_pixmap(matrix=fitz.Matrix(1.7,1.7)).save(D/'preview.png')
if __name__=='__main__':main()

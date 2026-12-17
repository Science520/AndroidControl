"""Plot aggregate rows alone. Requires Matplotlib with the bundled DejaVu fonts."""
from pathlib import Path
import csv,math,sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.ticker import MultipleLocator
matplotlib.rcParams.update({'font.family':'DejaVu Sans','font.size':8.4,'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
DIR=Path(__file__).resolve().parent
OUT=DIR/'paper'
navy='#1D3143'; blue='#156F9C'; ochre='#A4460D';green='#087563';gray='#627282'
def readcsv(c,tab):
    with (DIR/f'{c}_{tab}.csv').open() as f:return list(csv.DictReader(f))
def save(fig,key):
    fig.savefig(OUT/(key+'.pdf'),metadata=dict(Creator='Matplotlib',CreationDate=None,ModDate=None),bbox_inches='tight',pad_inches=.025)
    plt.close(fig)
def layout():
    fig,ax=plt.subplots(figsize=(3.25,1.48))
    ax.set(xlim=(0,1),ylim=(0,1));ax.axis('off')
    ax.text(.00,.95,'Past records',weight='bold',color=navy)
    for x,t in [(.28,'older q'),(.74,'newer p')]:ax.text(x,.805,t,ha='center',color=gray)
    for i,a in enumerate(['X','Z']):
        y=.62-i*.235
        ax.text(0,y,a,va='center',weight='bold',color=navy)
        for j,v in enumerate(['scroll','click']):
            k='action' if i!=j else 'kind'
            x=.275+j*.46
            rect=FancyBboxPatch((x-.21,y-.093),.43,.17,boxstyle='round,pad=0.007,rounding_size=0.02',fc='#E3EFF6' if k=='action' else '#FAE9DD',ec='none')
            ax.add_patch(rect)
            ax.text(x+.005,y-.007,k+' = '+v,va='center',ha='center',color=blue if k=='action' else ochre,family='DejaVu Sans Mono',fontsize=7.5)
    ax.text(0,.165,'Response prefix',weight='bold',color=navy,va='center')
    ax.text(.49,.165,'two possible endings',color=gray,va='center',fontsize=7.9)
    ax.text(0,-.005,'{"action":"click"}  vs.  {"action":"click","',family='DejaVu Sans Mono',fontsize=7.9,va='center')
    save(fig,'intervention')
def benefits():
    cohorts=['C','E','O','G']
    fig,ax=plt.subplots(figsize=(2.90,2.1))
    bounds=[]
    for i,c in enumerate(cohorts):
        y=3-i
        d={r['metric']:r for r in readcsv(c,'effects') if r['group']=='all'}
        if i%2==1:ax.axhspan(y-.46,y+.46,color='#F0F4F6',lw=0)
        for j,(arm,lab,clr,mk) in enumerate([('T','action',ochre,'o'),('T_event','event',gray,'s'),('T_kind','kind',blue,'D')]):
            r=d['Y_'+arm+'-D'];t=float(r['est'])
            low,high=map(float,[r['lo'],r['hi']]);bounds.extend([low,high])
            a=y+.24-.24*j
            ax.errorbar(t,a,xerr=[[t-low],[high-t]],color=clr,fmt=mk,capsize=2,lw=1.15,markersize=4,label=lab if not i else None)
            if c=='E' and j!=1:ax.hlines(a,float(r['adjlo']),float(r['adjhi']),color=clr,lw=.6)
    ax.axvline(0,color=navy,lw=.85,linestyle='--')
    ax.set_yticks(range(3,-1,-1),['C   discovery','E   replication','O   transfer','G   goal only'])
    ax.tick_params(axis='y',length=0,labelsize=8)
    ax.set_xlim(min(bounds)-1,max(bounds)+1);ax.xaxis.set_major_locator(MultipleLocator(5 if max(bounds)-min(bounds)<32 else 10))
    ax.set_ylim(-.47,3.47);ax.spines['left'].set_visible(False)
    ax.set_xlabel('Strict gain over omission (pp)')
    ax.legend(ncol=3,loc='lower center',bbox_to_anchor=(.41,1.00),frameon=False,columnspacing=1,handletextpad=.23)
    save(fig,'benefits')
def flow():
    fig,ax=plt.subplots(figsize=(3.08,1.60))
    for i,c in enumerate('CEOG'):
        r=[a for a in readcsv(c,'transitions') if a['before']=='T' and a['after']=='T_kind' and a['source']=='I' and a['policy']=='all']
        n=sum(int(a['n']) for a in r);d={a['dest']:int(a['n']) for a in r};x=0
        for f,k,col in [('Y','correct',green),('W','valid error',ochre),('I','invalid',gray)]:
            t=d[f]/n if n else 0
            ax.barh(3-i,t,left=x,height=.68,color=col,label=k if not i else None)
            if t>.049:ax.text(x+t/2,3-i,str(d[f]),color='white',ha='center',va='center',fontsize=8,weight='bold')
            x+=t
        if not n:ax.text(0,3-i,'No invalid actions',va='center',fontsize=8)
        ax.text(1.02,3-i,str(n),va='center',fontsize=8,color=navy)
    ax.text(1.02,3.6,'total',fontsize=7.2,color=navy)
    ax.set_yticks(range(3,-1,-1),list('CEOG'))
    ax.set_xticks([0,.5,1],['0%','50%','100%'])
    ax.legend(loc='lower left',bbox_to_anchor=(-.07,1.025),frameon=False,ncol=3,fontsize=7.8,columnspacing=.8,handlelength=.9,handletextpad=.5)
    ax.set_xlim(0,1);ax.spines['left'].set_visible(False);ax.tick_params(axis='y',length=0)
    save(fig,'flows')
if __name__=='__main__':
    layout()
    if 'example' not in sys.argv:benefits();flow()

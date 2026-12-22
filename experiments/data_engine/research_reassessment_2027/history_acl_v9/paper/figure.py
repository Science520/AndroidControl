"""Only aggregate inputs from the v7 reanalysis and ten paired seed counts."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import t
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
here=Path(__file__).resolve().parent
src=here.parent.parent/'history_acl_v8'
rates={}
for line in (src/'v7_reanalysis.md').read_text().splitlines():
    if not line.startswith(('| complete','| type','| mixed')):continue
    a,f,g,n,m,status,extra=(i.strip() for i in line.split('|')[1:-1])
    rates[a,f,g]=100*int(m if f=='T' else status)/int(n)
data=pd.read_csv(src.parent/'history_acl_v7/counts.csv')
h=data[(data.phase=='train')&(data.panel=='R')&data.cell.str.startswith('H')]
res=h.groupby(['seed','arm'])[['n','Y']].sum()
assert (res.n==1662).all()
y=(100*res.Y/res.n).unstack()
plt.rcParams.update({'font.size':8.8,'font.family':'DejaVu Sans','pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False})
fig,axs=plt.subplots(1,3,figsize=(7.05,2.46),gridspec_kw={'width_ratios':[1,1,1.04]})
arms=['complete','type','mixed'];names=['Full','Short','Mix'];colors=['#425b78','#ab4d25','#007a76']
for ax in axs:
    ax.set_axisbelow(True)
    ax.grid(axis='y',color='#dce1e6',lw=.65)
    ax.tick_params(length=0,pad=3)
    ax.spines['bottom'].set_color('#9BA9B5')
for ax,f,title in zip(axs[:2],['T','X'],['(a) Omission (%)','(b) Status emitted (%)']):
    for i,a in enumerate(arms):
        for j,g in enumerate(['shown','absent']):
            x=i+(.19 if j else -.19);v=rates[a,f,g]
            ax.bar(x,v,.33,color='white' if j else colors[i],edgecolor=colors[i],lw=1,hatch='////' if j else None)
            ax.text(x,v+.9,f'{v:.1f}' if v else '0',ha='center',fontsize=7.2)
    ax.set(xticks=range(3),xticklabels=names,ylim=(0,26.5),yticks=[0,10,20],xlim=(-.56,2.55))
    ax.set_title(title,fontsize=9.2,loc='left',weight='bold')
ax=axs[-1]
ax.axhline(0,color='#667782',lw=.8)
for j,level in enumerate([-2,-1.25]):ax.axhline(level,color='#7d8998',ls='--' if not j else ':',lw=1)
for i,a in enumerate(arms[1:]):
    z=(y[a]-y.complete).values
    ax.scatter(i+np.linspace(-.21,.21,len(z)),z,s=11,color=colors[i+1],alpha=.58,lw=0)
    ax.errorbar(i,z.mean(),yerr=t.ppf(.975,9)*z.std(ddof=1)/np.sqrt(10),fmt='D',color='#102539',ms=4,capsize=4,lw=1.6)
ax.set(xticks=[0,1],xticklabels=['Short','Mix'],yticks=[-4,-3,-2,-1,0,1],xlim=(-.52,1.52),ylim=(-4.8,1.6))
ax.set_title('(c) Agreement Δ (pp)',fontsize=9.2,loc='left',weight='bold')
fig.legend(handles=[Patch(fc='#506779',label='Type shown'),Patch(fc='white',ec='#506779',hatch='////',label='Type absent')],loc='lower left',bbox_to_anchor=(.045,0),ncol=2,frameon=False)
fig.text(.704,.055,'◆  Mean and 95% CI',color='#102539')
fig.subplots_adjust(left=.045,right=.99,wspace=.31,bottom=.23,top=.86)
fig.savefig(here/'diagnosis.pdf',bbox_inches='tight',pad_inches=.02)

"""Render the proposed figure exclusively from measured aggregate data."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
d=Path(__file__).resolve().parent
data=json.loads((d/'aggregate.json').read_text())
plt.rcParams.update({'font.size':10,'pdf.fonttype':42,'font.family':'DejaVu Sans','text.color':'#193249',
                     'axes.titlecolor':'#193249','axes.labelcolor':'#193249','xtick.color':'#40556b',
                     'ytick.color':'#193249','axes.spines.top':False,'axes.spines.right':False,
                     'axes.spines.left':False,'axes.spines.bottom':False})
ink,teal,sienna='#193249','#007873','#b54d23'
fig,(a,b)=plt.subplots(1,2,figsize=(11.8,4.55),gridspec_kw={'width_ratios':[1.1,1]})
fig.subplots_adjust(left=.17,right=.973,bottom=.235,top=.695,wspace=.63)
fig.text(.02,.91,'How an empty log changes the next proposed action',fontsize=17,weight='bold')
fig.text(.02,.835,'AndroidControl validation   /   137 episodes   /   3 fitted policies   /   archived predictions',color='#526579',fontsize=10)
a.set_title('A    Agreement change',loc='left',weight='bold',pad=16)
b.set_title('B    Later steps only',loc='left',weight='bold',pad=16)
for ax in (a,b):
    ax.grid(axis='x',color='#dfebec')
    ax.set_axisbelow(True)
    ax.tick_params(length=0,pad=6)
a.axvline(0,color=ink,lw=1)
a.set_yticks([3,2,1,0],['Launch starts   (45)','Other starts   (92)','Later   (553)','Shared-type\ninteraction'])
a.set_ylim(-.52,3.6)
a.set_xlim(-53,37)
a.set_xticks([-40,-20,0,20])
for pos,z in zip([3,2,1,0],[data['start_launch'],data['start_other'],data['later'],data['standardized']['pooled']['interaction']]):
    color=sienna if pos==3 else teal if pos>0 else ink
    x=z['pp']
    low,hi=z['ci']
    a.errorbar(x,pos,xerr=[[x-low],[hi-x]],fmt='o' if pos else 'D',capsize=4,color=color,lw=2)
    a.text(x,pos+.18,f'{x:+.1f}',ha='center',weight='bold',color=color)
a.set_xlabel('Field deleted minus literal “none” (points)',labelpad=10)
b.set_yticks([2,1,0],['“none”','Field deleted','Native history'])
b.set_ylim(-.47,2.55)
b.set_xlim(-1.3,73)
b.set_xticks([0,20,40,60])
b.xaxis.set_major_formatter(PercentFormatter(100,0))
for y,k in zip([2,1,0],['N','D','I2']):
    for delta,metric,color,marker,title in [(.16,'accuracy',teal,'o','Agreement'),(-.16,'launch',sienna,'s','App launch')]:
        z=data['cells'][k]['later'][metric]
        x=z['pp']
        lo,hi=z['ci']
        b.errorbar(x,y+delta,xerr=[[x-lo],[hi-x]],fmt=marker,color=color,lw=1.8,capsize=3,label=title if y==2 else None)
        b.text(hi+1.5,y+delta,f'{x:.1f}',color=color,va='center',weight='bold',fontsize=9)
b.legend(frameon=False,loc='upper center',bbox_to_anchor=(.5,-.13),ncol=2,fontsize=9)
fig.text(.02,.035,'Bars show paired 95% episode bootstrap intervals. Shared types are clicks, scrolls and back. Launches count proposals only.',fontsize=9,color='#526579')
fig.savefig(d/'figure.png',dpi=160)
fig.savefig(d/'figure.pdf',metadata={'CreationDate':None})


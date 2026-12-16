"""Produce aggregate tables and vector figure only after the decision and validation."""
from pathlib import Path
import json,csv,hashlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import numpy as np
from health import n,j,read
def table(file,lines):
    with (n/file).open('w') as f:
        w=csv.DictWriter(f,fieldnames=lines[0].keys(),lineterminator='\n')
        w.writeheader()
        w.writerows(lines)
    print(file,len(lines))
def stats(d):
    return dict(count=d['sum'],states=d['states'],episodes=d['episodes'],predictions=d['seed_steps'],pct_or_points=d['pp'],
        low=d['ci'][0],high=d['ci'][1],seed_20261125=d['per_seed'][0],seed_20261126=d['per_seed'][1],seed_20261127=d['per_seed'][2],draws=d['defined_draws'])
def output():
    assert read(j/'follow.exit')==0
    gate=read(j/'confirm.gate.json')
    phases=['pilot','full']
    if gate['decision']=='GO':
        phases.append('confirm')
    cells=[];changes=[];transitions=[];health=[];timing=[];results={}
    for ph in phases:
        valid=read(j/f'{ph}.valid')
        path=n/f'{ph}_scores.json'
        assert hashlib.sha256(path.read_bytes()).hexdigest()==valid['scored']
        s=results[ph]=read(path)
        timing.extend(dict(phase=ph,**z) for z in read(n/f'{ph}_timing.json'))
        z=read(n/f'{ph}_gpu.json')
        for g in z['gpus']:
            a=dict(phase=ph,**g)
            a['jobs']=','.join(a['jobs'])
            a.setdefault('first_active_after_exit_s','')
            a.setdefault('verified_after_exit_s','')
            health.append(a)
        for group,grp in s['groups'].items():
            for key,dest in (('cells',cells),('contrasts',changes)):
                for name,v in grp[key].items():
                    for met,data in v.items():
                        dest.append(dict(phase=ph,group=group,arm_or_contrast=name,metric=met,**stats(data)))
        for k,parts in [(s['primary'],s['primary_partition'])]+[('flag-'+k+' (launch starts)',v) for k,v in s.get('required_launch_transitions',{}).items()]:
            for typ,row in parts.items():
                if 'net' not in row:continue
                transitions.append(dict(phase=ph,contrast=k,transition=typ,pairs=row['count'],gains=row['gains'],losses=row['losses'],**stats(row['net'])))
    add=read(n/'additive.json')
    changes.append(dict(phase='full',group='interrupted',arm_or_contrast='Full-U',metric='accuracy',**stats(add['full_minus_u'])))
    for name,rows in [('cells',cells),('contrasts',changes),('launch_transitions',transitions),('gpu',health),('timing',timing)]: table(name+'.csv',rows)
    draw(results,add)
def draw(r,add):
    navy,teal,rust,gray='#183652','#006D66','#AA481D','#54667D'
    plt.rcParams.update({'font.size':10,'text.color':navy,'axes.labelcolor':navy,'axes.titlecolor':navy,
                        'pdf.fonttype':42,'xtick.color':gray,'ytick.color':navy,'font.family':'DejaVu Sans'})
    fig=plt.figure(figsize=(12,4.9 if 'confirm' not in r else 7.8))
    high=fig.get_figheight()
    def coord(inches):return 1-inches/high
    def block(x,y,w,t):
        return fig.add_axes([x,coord(y+t),w,t/high])
    fig.text(.022,coord(.34),'What does an unavailable action log communicate?',weight='bold',fontsize=17)
    fig.text(.022,coord(.65),'AndroidControl    /    Three fitted policies    /    Offline next-action proposals',color=gray,fontsize=10.5)
    p=r['pilot']['groups']['interrupted']
    f=r['full']['groups']['interrupted']
    c=f['cells']
    labs={'N':'Literal none','D':'Field omitted','U':'Unavailable (U)','R':'Progress (R)','Full':'Full prefix','I2':'Native ≤3'}
    def style(ax,labels):
        for sp in ax.spines.values():sp.set_visible(False)
        ax.set_yticks(range(len(labels)),labels)
        ax.set_ylim(len(labels)-.5,-.5)
        ax.tick_params(axis='both',length=0,pad=5)
        ax.set_axisbelow(True)
        ax.grid(axis='x',color='#dfe6ed',lw=.75)
        ax.xaxis.set_major_locator(MaxNLocator(5,integer=True))
    def panel(ax,labs,c):
        style(ax,list(labs.values()))
        for i,k in enumerate(labs):
            for met,color,offset,mrk in [('accuracy',teal,-.14,'o'),('launch',rust,.14,'s')]:
                t=c[k][met]; value=t['pp'];lo,hi=t['ci']
                ax.errorbar(value,i+offset,xerr=[[value-lo],[hi-value]],fmt=mrk,color=color,ms=5,lw=1.55,capsize=2.3)
        ax.set_xlim(-2, max(max(c[k][m]['ci'][1] for k in labs) for m in ('accuracy','launch'))+4)
        ax.set_xlabel('Share of proposals (%)',labelpad=7)
    def contrast(ax,labels,stats,highlight):
        style(ax,labels)
        ax.axvline(0,color=gray,lw=1)
        for i,t in enumerate(stats):
            value=t['pp'];lo,hi=t['ci']
            color=teal if i==highlight else navy
            ax.errorbar(value,i,xerr=[[value-lo],[hi-value]],fmt='D' if i==highlight else 'o',color=color,ms=6,lw=1.7,capsize=3)
            ax.text(1.04,i,f'{value:+.2f}  [{lo:.2f}, {hi:.2f}]',transform=ax.get_yaxis_transform(),ha='left',va='center',fontsize=9.2,fontweight='bold' if i==highlight else 'normal',color=color)
        ax.set_xlabel('Agreement difference (points)',labelpad=7)
        ax.margins(x=.1)
    fig.text(.023,coord(1.07),'A    Discovery  ·  553 later states',weight='bold',fontsize=11)
    fig.text(.461,coord(1.07),'B    Paired differences on the same states',weight='bold',fontsize=11)
    fig.text(.14,coord(1.36),'●  Agreement',color=teal,fontsize=9.8)
    fig.text(.263,coord(1.36),'■  App launch',color=rust,fontsize=9.8)
    panel(block(.138,1.49,.275,2.34),labs,c)
    z=[p['contrasts'][k]['accuracy'] for k in ['R-U','U-D','R-D']]+[add['full_minus_r'],add['full_minus_u']]
    contrast(block(.585,1.49,.224,2.34),['R − U','U − omission','R − omission','Full − R','Full − U'],z,0)
    if 'confirm' in r:
        gg=r['confirm']['groups']
        mid=gg['interrupted']
        fig.text(.023,coord(4.78),'C    Confirmation  ·  1,000 interruptions',weight='bold',fontsize=11)
        fig.text(.461,coord(4.78),'D    Progress disclosure and launch cost',weight='bold',fontsize=11)
        panel(block(.138,4.99,.275,1.79),{'D':'Field omitted','U':'Unavailable (U)','U2':'Unknown (U2)','flag':'Ongoing (R2)'},mid['cells'])
        t=[mid['contrasts'][k]['accuracy'] for k in ['flag-U2','flag-D','flag-U']]+[gg['required_launch_start']['contrasts']['flag-N']['accuracy']]
        contrast(block(.585,4.99,.224,1.79),['R2 − U2','R2 − omission','R2 − U','Launch starts¹'],t,0)
        fig.text(.023,coord(7.41),'¹ Starting status versus literal none on 296 demonstrated launch starts. Discovery and confirmation are estimated separately.',fontsize=9,color=gray)
    fig.text(.023,.033,'Bars show 95% paired episode bootstrap intervals. Diamonds mark the progress contrasts. Launch proposals do not establish a task reset.',fontsize=9,color=gray)
    fig.savefig(n/'history.pdf',metadata={'CreationDate':None})
    fig.savefig(n/'history.png',dpi=170)
    plt.close(fig)
if __name__=='__main__':output()

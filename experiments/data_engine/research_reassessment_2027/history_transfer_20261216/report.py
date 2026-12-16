"""Render only verified aggregate results, with no access to raw responses or targets."""
from design import *
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
def table(name,data):
    with (N/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(data)
def flat(metric):
    return {**{k:v for k,v in metric.items() if k!='seeds'},'policies_pp':' | '.join(f'{s:+.6f}' for s in metric['seeds'])}
def run():
    gate=get(N/'gate_A.json')
    assert digest(N/'gate_A.json')==get(N/'gate_A_digest.json')['sha256']
    assert digest(N/'A_scores.json')==gate['score_sha']
    transfer=(N/'transfer.json').exists()
    names=['A']+(['B3','B9'] if transfer else [])
    estimates={k:get(N/f'{k}_scores.json') for k in names}
    cells=[];deltas=[];tokens=[]
    for k,e in estimates.items():
        token=get(N/f'{k}_tokens.json')
        for i,a in enumerate(ARMS):
            v=e['cells'][a]
            m=v['accuracy']
            cells.append(dict(phase=k,arm=a,episodes=m['n'],proposals=m['n']*len(m['seeds']),correct=m['net'],agreement_pct=m['pp'],low=m['lo'],high=m['hi'],policy_pct=flat(m)['policies_pp'],**{key:x for key,x in v.items() if key!='accuracy'}))
            tokens.append(dict(phase=k,arm=a,mean=token['mean'][i],minimum=token['min'][i],maximum=token['max'][i],**token['counts']))
        for subset in ('overall','subset'):
            for label,m in e[subset].items():
                deltas.append(dict(phase=k,group=subset,contrast=label,**flat(m)))
    if transfer:
        d=get(N/'transfer.json')['9B_minus_3B_H_D']
        deltas.append(dict(phase='B',group='overall',contrast='9B minus 3B H-D',**flat(d)))
    table('agreement.csv',cells);table('effects.csv',deltas);table('tokens.csv',tokens)
    navy='#142D47';teal='#007568';blue='#2764A4';orange='#A7491B';grey='#55677C'
    plt.rcParams.update({'font.family':'DejaVu Sans','pdf.fonttype':42,'text.color':navy,'xtick.color':grey,'font.size':10})
    fig=plt.figure(figsize=(12,7.55))
    def text(x,y,msg,size=11,color=navy,weight='normal',**kw):
        fig.text(x,y,msg,fontsize=size,color=color,weight=weight,**kw)
    text(.028,.941,'Which parts of recent action history help?',20,weight='bold')
    text(.029,.895,'AndroidControl   /   Cohort A   /   1,000 interruptions   /   Three fixed 3B adapters   /   Offline next-action agreement',11,grey)
    text(.03,.818,'A    Recent history in the 3B decision cohort',13,weight='bold')
    text(.532,.818,'B    Reversal on changed, equal-length inputs',13,weight='bold')
    def forest(bounds,vals,labels,colors,xlim,ticks,unit='Agreement difference (percentage points)',ref=False):
        left,bottom,width,height=bounds
        ax=fig.add_axes(bounds)
        ax.set_xlim(*xlim);ax.set_ylim(-.62,len(vals)-.38)
        ax.set_xticks(ticks);ax.set_yticks([])
        ax.tick_params(length=0,pad=5,labelsize=9)
        ax.grid(axis='x',color='#DAE2EB',linewidth=.7)
        ax.set_axisbelow(True)
        ax.axvline(0,color=grey,lw=1)
        if ref:ax.axvline(5,color=orange,lw=1.1,ls='--')
        for sp in ax.spines.values():sp.set_visible(False)
        ax.set_xlabel(unit,color=grey,fontsize=9,labelpad=7)
        for i,(x,name,color) in enumerate(zip(vals,labels,colors)):
            y=len(vals)-1-i
            trans=ax.get_yaxis_transform()
            ax.text(-.055,y,name,ha='right',va='center',transform=trans,fontsize=10)
            pp,lo,hi=x['pp'],x['lo'],x['hi']
            ax.plot([lo,hi],[y,y],lw=1.7,c=color)
            ax.plot([lo,hi],[y,y],ls='none',marker='|',ms=6,c=color)
            ax.scatter([pp],[y],s=35,color=color,zorder=4)
            ax.text(1.04,y,f'{pp:+.2f}  [{lo:.2f}, {hi:.2f}]',transform=trans,va='center',fontsize=9,color=color)
    def scale(v,step):
        a=step*np.floor(min([x['lo'] for x in v]+[0])/step)
        b=step*np.ceil(max([x['hi'] for x in v]+[0])/step)
        if a==b:a,b=-step,step
        return (a-.3*step,b+.3*step),np.arange(a,b+step,step)
    e=estimates['A'];m=e['overall']
    labels=['H-D','H-R2','H-U2','T-D','H-T','H-HR','T-TR','interaction']
    v=[m[z] for z in labels]
    forest([.142,.435,.208,.35],v,[k.replace('-',' − ').replace('interaction','Interaction') for k in labels],[teal]*2+[navy]*6,*scale(v,5),ref=True)
    order=['H-HR','T-TR','interaction']
    text(.536,.767,f"Cohort A   /   {e['subset_n']} eligible episodes",10,grey)
    sub=[e['subset'][k] for k in order]
    forest([.646,.56,.19,.18],sub,['H − HR','T − TR','Interaction'],[teal,blue,navy],*scale(sub,2))
    text(.536,.407,'Both reversals must change the input and preserve its token count.',9.5,grey)
    text(.03,.317,'C    Cross-model validation' if transfer else 'C    Agreement by input condition',13,weight='bold')
    if transfer:
        v=[estimates[k]['overall'][x] for x in ('H-D','H-R2') for k in ('B3','B9')]+[d]
        forest([.287,.137,.406,.156],v,['3B   H − D','9B   H − D','3B   H − R2','9B   H − R2','9B − 3B   change in H − D'],[teal,blue,teal,blue,navy],*scale(v,5),ref=True)
    else:
        for i,(a,lbl) in enumerate(zip(ARMS,['Omitted','Unknown','Ongoing','Recent','Types','Reversed','Rev. types'])):
            x=.093+i*.135
            v=e['cells'][a]['accuracy']
            text(x,.249,f'{a} · {lbl}',9.5,grey,ha='center')
            text(x,.188,f"{v['pp']:.2f}%",15,teal if a=='H' else navy,'bold',ha='center')
            text(x,.147,f"[{v['lo']:.2f}, {v['hi']:.2f}]",9,grey,ha='center')
    text(.03,.054,'H = recent actions with arguments. T = action types. HR and TR reverse the corresponding records. Interaction = (H − HR) − (T − TR).',9,grey)
    text(.03,.029,'95% intervals use 10,000 paired episode bootstrap draws. The dashed line marks the prespecified five-point threshold for H − D.',9,grey)
    fig.savefig(N/'history_transfer.pdf',metadata={'CreationDate':None})
    fig.savefig(N/'history_transfer.png',dpi=160)
    plt.close(fig)
    log(len(cells),'arm summaries',len(deltas),'effects and figure')
if __name__=='__main__':run()

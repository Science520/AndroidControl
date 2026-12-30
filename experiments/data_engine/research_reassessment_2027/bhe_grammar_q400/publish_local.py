"""Local paper assets only, driven entirely by aggregate CSVs."""
from summary_stats import *
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.ticker import MaxNLocator
import tempfile
from PIL import Image
import fitz
def paper(folder):
    f=pd.read_csv(folder/'contrasts.csv')
    y=f[f.metric=='Y'].set_index(['family','estimate'])
    def triple(f,k):
        r=y.loc[f,k]
        return np.array([r['mean'],r.lo,r.hi])
    mpl.rcParams.update({'font.family':'STIXGeneral','mathtext.fontset':'stix','font.size':10,'pdf.fonttype':42,
                         'svg.fonttype':'none','svg.hashsalt':'q400','axes.spines.top':False,'axes.spines.right':False,
                         'axes.spines.left':False,'axes.edgecolor':'#777777','text.color':'#202328',
                         'axes.labelcolor':'#202328','xtick.color':'#202328','ytick.color':'#202328'})
    fig,axes=plt.subplots(1,2,sharey=True,figsize=(6.8,2.95))
    fig.subplots_adjust(left=.10,right=.986,top=.78,bottom=.24,wspace=.12)
    yt=y[['lo','hi']].loc[pd.IndexSlice[:,CONDITIONS],:].to_numpy()
    low,high=yt.min(),yt.max()
    margin=max(1.,.13*(high-low))
    for ax,f,title in zip(axes,'TX',['A   Shortened history (T)','B   Extra fields (X)']):
        ax.set_xlim(-.28,1.28);ax.set_ylim(low-margin,high+margin)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=5,steps=[1,2,2.5,5,10]))
        ax.grid(axis='y',lw=.5,color='#dbdfe0')
        ax.tick_params(length=0,pad=4)
        ax.set_title(title,fontsize=11,fontweight='bold',loc='left',pad=7)
        ax.set_xticks([0,1],['Free (F)','Grammar (G)'])
        for arm,offset,color,marker,line,label in [('S',-.035,'#45404f','o','--','Sham (S)'),('Z',.035,'#007263','D','-','BHE (Z)')]:
            mean,lo,hi=np.stack([triple(f,arm+k) for k in 'FG']).T
            ax.errorbar(np.arange(2)+offset,mean,yerr=[mean-lo,hi-mean],color=color,marker=marker,ms=5.1,
                mfc='white' if arm=='S' else color,mew=1.15,ls=line,lw=1.5,elinewidth=1.1,capsize=3.2,label=label,zorder=3)
    axes[0].set_ylabel('Full-action agreement (%)',labelpad=6)
    fig.legend(*axes[0].get_legend_handles_labels(),loc='upper center',ncol=2,frameon=False,bbox_to_anchor=(.52,1.016),handlelength=2.4)
    fig.text(.54,.04,'Bars show unadjusted 95% t intervals across eight paired seeds.',ha='center',fontsize=9)
    assert axes[0].get_ylim()==axes[1].get_ylim()
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        for fmt,metadata in [('pdf',{'CreationDate':None,'ModDate':None}),('svg',{'Date':None}),('png',{})]:
            path=Path(tmp)/('interaction.'+fmt)
            fig.savefig(path,dpi=400,facecolor='white',transparent=False,metadata=metadata)
            if fmt=='pdf':
                with fitz.open(path) as pdf:
                    assert len(pdf)==1 and len(pdf[0].get_images())==0
                    assert 'Grammar' in pdf[0].get_text()
            if fmt=='png':
                with Image.open(path) as im:
                    assert im.size==(2720,1180) and im.convert('RGBA').getchannel('A').getextrema()==(255,255)
                    log('raster',im.size,im.mode)
            dst=folder/path.name
            if dst.exists():assert digest(path)==digest(dst)
            else:os.link(path,dst)
            log('checked',dst.name,dst.stat().st_size,digest(dst))
    plt.close(fig)
    lines=[r'\begin{table*}[t]',r'\centering\small',r'\setlength{\tabcolsep}{4pt}',r'\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}lrrrrrrr@{}}',r'\toprule',
        r'Family & Sham F & Sham G & BHE F & BHE G & $\Delta_F$ & $\Delta_G$ & $\Gamma$ \\',r'\midrule']
    for fam in 'TX':
        entries=[triple(fam,k) for k in CONDITIONS+['delta_F','delta_G','Gamma']]
        lines.append(fam+' & '+' & '.join(('$%.2f$'%m if i<4 else '$%+.2f$'%m) for i,(m,l,h) in enumerate(entries))+r' \\')
        lines.append(' & '+' & '.join(r'{\scriptsize $[%.2f,%.2f]$}'%(l,h) for m,l,h in entries)+r' \\')
    lines += [r'\bottomrule',r'\end{tabular*}',r'\caption{Full-action agreement (\%) on Q400 for shortened (T) and extra-field (X) histories. F denotes free greedy decoding and G the open grammar. Differences in percentage points are BHE minus Sham within each decoder, with $\Gamma=\Delta_G-\Delta_F$. Brackets give unadjusted 95\% Student intervals over eight seeds, paired for contrasts.}',r'\label{tab:bhe-grammar-q400}',r'\end{table*}']
    put(folder/'interaction.tex','\n'.join(lines)+'\n')
if __name__=='__main__':paper(Path(sys.argv[1]) if len(sys.argv)>1 else O)

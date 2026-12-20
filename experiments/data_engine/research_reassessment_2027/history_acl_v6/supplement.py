"""Check equal-count gradient cancellation and render the full wording audit."""
from audit import *
def cancellation():
    tests=[]
    for seed in range(5101,5111):
        plan=read(Q/f'{seed}.plans')
        a,b=plan['fixed'],plan['all_four']
        assert len(a)==len(b)==15996
        changed=[]
        for j in range(0,len(a),4):
            block=a[j:j+4];other=b[j:j+4]
            assert [i for i,k in block]==[i for i,k in other]
            assert co.Counter(k for i,k in block)==co.Counter(k for i,k in other)
            assert [k[1] for i,k in block]==[k[1] for i,k in other]
            for o in 'ak':
                rows=[(i,h) for (i,(h,t)),(_,v) in zip(block,other) if o==t and h!=v[0]]
                assert sum(1 if h=='a' else -1 for i,h in rows)==0
                changed.extend([j+t for t in range(len(rows))])
        assert len(changed)==6448 and min(changed)>=7996
        lr=np.array([min(i/40,(3999-i)/3959) for i in range(3999)])
        tests.append(dict(seed=seed,first_changed_step=min(changed)//4+1,flips=len(changed),joint_count_failures=0,lr_remaining=lr[min(changed)//4:].sum()/lr.sum()))
    write('cancellation',tests)
def word():
    a=list(csv.DictReader((W/'word_effects.csv').open()))
    b=list(csv.DictReader((Z/'extra_cells.csv').open()))
    t=[r'\begin{table}[ht]\centering\fontsize{10}{12}\selectfont',r'\setlength{\tabcolsep}{3pt}\begin{tabular}{@{}lrrrrrr@{}}\toprule',
       r'& \multicolumn{3}{c}{Fixed} & \multicolumn{3}{c}{All-four}\\',
       r'Cue & $K_s$ & $M$ & Field & $K_s$ & $M$ & Field\\\midrule']
    for label in 'L1 E1 L2 E2 L3 E3 L4 E4 P'.split():
        vals=[label]
        for arm in ['fixed','all_four']:
            for metric in ['K_same','T_M']:
                v,=[float(r['pp']) for r in a if r['measure']==metric and r['arm']==arm and r['word']==label]
                vals.append(f'{v:.2f}')
            x=[int(r['wrong']) for r in b if r['panel']=='N' and r['condition']==label and r['arm']==arm and r['cell'][0]=='H']
            assert len(x)==4
            vals.append(str(sum(x)))
        t.append(' & '.join(vals)+r'\\')
    t.extend([r'\bottomrule\end{tabular}',r'\caption{All nine binding instructions at seed 5101. $K_s$ denotes $K_{\rm same}$ in points. $M$ is the T omission percentage. Field counts wrong contracts under H across four cells, 2,248 requests per arm and wording.}\end{table}'])
    (Z/'paper/words.tex').write_text('\n'.join(t)+'\n')
if __name__=='__main__':cancellation();word()

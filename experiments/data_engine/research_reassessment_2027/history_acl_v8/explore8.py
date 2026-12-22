"""Exploratory comparisons after viewing C. No claim or decision changes."""
from close8 import audit,interval,rows,W,csv
def main():
    delta=audit()
    with (W/'exploratory8.csv').open('w') as fp:
        w=csv.writer(fp,lineterminator='\n')
        w.writerow(['condition','metric','arm','reference','mean_pp','lo','hi'])
        for label,g,m in [('T',[3,4,5],'M'),('X',[6,7],'extra'),('H',[1,2],'Y'),('new',[8],'extra'),('plausible',[9],'extra')]:
            for a in ['deletion','insertion','both']:
                effect=interval(delta(a,g,m,b='sham'))
                w.writerow([label,m,a,'sham',*effect])
                print(label,m,a,' '.join(f'{x:+.2f}'for x in effect))
    for x in rows('C_summary.csv'):
        if x['condition'] in ('H','T','X'):
            print(x['arm'],x['condition'],*[f'{100*int(x[k])/int(x["n"]):.2f}'for k in ('Y','M','extra')])
    for a in ('complete','deletion','insertion','both','sham'):
        for cell,metric in [('Q3','M'),('Q7','extra')]:
            t=[x for x in rows('C_unseen.csv')if x['arm']==a and x['cell']==cell]
            print(a,cell,sum(int(x[metric])for x in t),sum(int(x['n'])for x in t))
if __name__=='__main__':main()

"""Compare greedy responses under the original and exchanged residuals. CPU only."""
from score4 import *
from recheck import decide, same_type
import csv
def getrows(d):
    t=read(d.parent/'launch.json')['tasks'][d.name]
    with (d/'probe').open() as f:
        for line,r in zip(f,read(Q/t['inference']),strict=True):
            h,meta,outputs=json.loads(line)
            assert r['meta']==meta and sha(dump(r))==h
            yield meta,outputs

def main():
    tok,ends=tokenizer()
    truth=read(B4/'N.gold')
    xs=read(B4/'N.cases')
    dest=Q/'patchN-1'
    assert read(dest/'audit.json')['success']
    groups=collections.defaultdict(list)
    for job,t in read(dest/'launch.json')['tasks'].items():
        for (word,z,act,i,key),r in getrows(dest/job):
            if (z,act)!=('T','click'):
                assert not {'greedy','exchange'}.intersection(r)
                continue
            gold=truth[xs[i]['source_id']]
            pair=[]
            for mode in ['greedy','exchange']:
                ids=r[mode]
                assert cut_tokens(ids,ends,tok.pad_token_id)==ids
                text=tok.decode(ids,skip_special_tokens=True)
                stop=ids[-1] in ends
                v=score(text,'a',gold,not stop)
                assert decide(text,gold,'a',stop)==(v['M'],v['I'],v['Y'])
                pair.append((v,same_type(text,'action',stop)))
            groups[t['seed'],word,key].append(pair)
    assert len(groups)==8
    data=[]
    for (s,w,h),rows in sorted(groups.items()):
        assert len(rows)==24
        out=dict(seed=s,word=w,history=h,n=len(rows),
                 switches=sum(int(x[1]!=y[1] and None not in (x[1],y[1])) for x,y in rows),
                 undeclared=sum(None in (x[1],y[1]) for x,y in rows))
        for j,mode in enumerate(['greedy','exchange']):
            out.update({mode+'_'+v:sum(r[j][0][v] for r in rows) for v in ['M','I','W','Y']})
        data.append(out)
    with (W/'free_interventions.csv').open('w') as f:
        tab=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n')
        tab.writeheader()
        tab.writerows(data)
if __name__=='__main__':main()

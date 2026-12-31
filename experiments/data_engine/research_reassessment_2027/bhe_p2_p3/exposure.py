"""Check training logs and pre-existing panel assignments without loading a model."""
from study import *
from formats import *
from select9 import template
from render9 import render9,rename,T
from collections import defaultdict
def audit():
    models=read(D/'models')
    train=read(Q/'family/train');ac=read(D/'cases')
    exclude={x['source_id'].split(':')[1] for x in train if x}
    assert all(x['source_id'].split(':')[1] not in exclude for x in ac['A'])
    checked={}
    for k,v in models.items():
        m,s,a=k[0],int(k[1:5]),k[-1]
        for parent in (True,False):
            folder=((A if m=='q' else Q)/v['parent'] if parent else A/v['folder']).parent
            f=folder/'exposures'
            if str(f) in checked:continue
            if m=='q':
                plan=read(Q/f'{s}.plans')['parent' if parent else a]
                for j,((i,key),line) in enumerate(zip(plan,rows(f),strict=True)):
                    assert line[:3]==[j//4+1,i,key] and train[i]
            else:
                plan=read(Q/f'family/{s}.plan')['parent' if parent else 'rows']
                for j,(idx,line) in enumerate(zip(plan,rows(f),strict=True)):
                    i,key=idx[:2];x=train[i];alter=len(idx)>2 and idx[2]
                    text=render9(x,a if alter else 'H',*key,sha(f'v8train|{s}|{j}'))
                    answer=T.dumps(rename(x['target'],key[1]))
                    assert line==[j,i,x['sha'],sha(text),sha(answer)]
            assert j==5999
            checked[str(f)]=digest(f)
    assert len(checked)==78
    put(D/'exposure',checked)
    go=V.parent.parent/'second_dataset/gui_odyssey'
    target={x['source_id'].split(':')[1] for x in ac['B']}
    rejected=set(read(D/'selection'))-target
    old=set(read(go/'eligible_episode_ids.json'))-target-rejected
    assert len(old)==4000
    source={x['episode_id']:x['goal'] for x in rows(go/'common/records_eligible.jsonl')}
    known={template(source[e]) for e in old}
    dis=[template(x['goal']) not in known for x in ac['B']]
    put(D/'normalized_disjoint',dis)
    log('exposure OK',len(checked),sum(dis))
if __name__=='__main__':audit()

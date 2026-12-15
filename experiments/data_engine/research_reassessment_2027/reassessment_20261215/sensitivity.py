"""Secondary tables for E1. Never print raw event or address data."""
from score import *

def analyze(keys,outputs):
    data=load(d/'gmail.json')
    row={x['id']:x for x in data}
    names=sorted(row)
    gr={x['key']:x['recipient'] for x in keys.values()}
    assert len(gr)==116 and len(set(gr.values()))==27
    print('recipient groups',len(set(gr.values())))
    masks={'all':np.ones(len(names),dtype=bool)}
    for label,fn in [('no_earlier_copy',lambda x:x['value'].casefold() not in dump(x['history'][:-1]).casefold()),
                     ('no_whitespace',lambda x:x['history'][-1]['text']==x['value']),
                     ('chip',lambda x:any(f.endswith('peoplekit_chip') for f in x['fields']))]:
        masks[label]=np.array([fn(row[k]) for k in names])
    masks['no_chip']=~masks['chip']
    masks['both_exclusions']=masks['no_whitespace'] & masks['no_earlier_copy']
    models_y=[]
    for model,out in zip(models,outputs,strict=True):
        assert out.keys()==keys.keys()
        z=metrics(keys,out)
        models_y.append(z[...,0])
        print(model,'D by speaker order',np.round((z[:,0,1,:,0]-z[:,0,0,:,0]-z[:,1,1,:,0]+z[:,1,0,:,0]).mean(0),4))
        print('other action by visible,user,order',np.round(1-z.sum(-1).mean(0),4))
    base=models_y[0]
    fitted=np.mean(models_y[1:],0)
    for label,m in masks.items():
        print(label,int(m.sum()),'episodes')
        for name,t in [('base',base),('B',fitted),('B-base',fitted-base)]:
            y=t[m].mean(-1)
            delta=y[:,0,1]-y[:,0,0]-y[:,1,1]+y[:,1,0]
            print(name,'P by visible,user',np.round(y.mean(0),4),'D',round(delta.mean(),4))
            if m.sum()>=30:
                print('episode',report(delta,np.array(names)[m]),'recipient',report(delta,np.array([gr[k] for k in names])[m]))

if __name__=='__main__':
    keys=read(d/'labels.jsonl')
    if sys.argv[1:]==['selftest']:
        oracle={}
        for key,k in keys.items():
            a,b,c,e=k['box']
            oracle[key]={'action':dict(action='click',x=(a+c)/2,y=(b+e)/2) if k['user'] else dict(action='wait')}
        analyze(keys,[oracle]*4)
    elif len(sys.argv)==1:analyze(keys,[read(d/'outputs'/(name+'.jsonl')) for name in models])
    else:raise SystemExit('sensitivity.py [selftest]')

"""Read-only CPU reproduction from the archived replies and tokenized training plans."""
from pathlib import Path
from collections import Counter,defaultdict
from datetime import datetime,timezone
import csv,math,json,sys
import numpy as np
from tokenizers import Tokenizer
W=Path(__file__).resolve().parent
P=W.parent
V7=P/'history_acl_v7/private'
V8=P/'history_acl_v8/private'
SEEDS=range(5106,5116)
MODEL=P.parents[2]/'experiments/remote_a100/runtime/models/qwen25_vl_3b/66285546d2b821cf421d4f5eb2576359d3770cd3'
FIELDS={'click':{'x','y'},'long_press':{'x','y'},'type':{'text'},'scroll':{'direction'},'open_app':{'app_name'},'back':set(),'wait':set(),'home':set()}
def log(*a):print(datetime.now(timezone.utc).isoformat(timespec='seconds'),*a,flush=True)
def get(p):return json.loads(p.read_bytes())
def save(name,rows):
    with (W/name).open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def unique(kv):
    if len(kv)!=len(dict(kv)):raise ValueError
    return dict(kv)
def score(raw,key,ref,terminated):
    try:d=json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _:1/0)
    except (ValueError,ZeroDivisionError,RecursionError):d=None
    if not terminated or not isinstance(d,dict):return (0,0,0,0)
    a=d.get(key)
    if not isinstance(a,str) or a not in FIELDS:return (0,0,0,0)
    need=FIELDS[a]
    surplus=bool(d.keys()-need-{key})
    missing=not need<=d.keys() and d.keys()&{'action','event','kind'}=={key}
    # Filtering uses the requested type only, never the reference or a replacement value.
    ok=a==ref['action'] and need<=d.keys()
    if ok and len(need)==2:
        ok=all(type(d[k])in(int,float) and 0<=d[k]<=1 for k in need) and math.hypot(d['x']-ref['x'],d['y']-ref['y'])<=.14
    elif ok and need:
        k,=need
        ok=isinstance(d[k],str) and (a!='scroll' or d[k] in ('up','down','left','right')) and d[k].strip().casefold()==ref[k].strip().casefold()
    return tuple(map(int,(ok and not surplus,ok,missing,surplus)))
def estimates(z):
    from scipy.stats import t
    v=np.array(z);assert v.shape==(10,)
    h=t.ppf(.975,9)*v.std(ddof=1)/math.sqrt(10)
    return np.array([v.mean(),v.mean()-h,v.mean()+h])
def gold(panel):
    g=get(V8/(panel+'.gold'))
    return [g[x['source_id']] for x in get(V8/(panel+'.cases'))]
def replies():
    refs={k:gold(k)for k in 'RQ'}
    types={i for i,v in enumerate(refs['R']) if v['action']=='type'}
    train=[json.loads(l)['target']for l in (P/'lora/data/train_subset.jsonl').open()]
    norm=lambda s:s.strip().casefold()
    vocab={norm(y['text'])for y in train if y['action']=='type'}
    assert len(types)==37 and not any(norm(refs['R'][i]['text']) in vocab for i in types)
    log('R typing references unreachable',len(types))
    data=defaultdict(dict)
    for home,prefix,cells in [(V7,('control','follow','last'),['Teeb','Tkeb','Teep','Tkep']),(V8,('bbase',),['g0','g1','g2','g3']),(V8,('cfit','cref'),['Q'+str(i) for i in range(3,10)])]:
        panel='Q' if 'cfit' in prefix else 'R'
        for file in sorted(home.glob('*-1/launch.json')):
            if not file.parent.name.startswith(prefix):continue
            assert get(file.parent/'audit.json')['success']
            for j,u in get(file)['tasks'].items():
                arm='grammar' if 'bbase'in prefix else u['c']
                if home==V7 and arm not in ('complete','mixed'):continue
                folder=file.parent/j
                with (folder/'outputs').open()as stream:
                    for z,line in zip(get(folder/'scores'),stream,strict=True):
                        c,i=z['cell'],z['i']
                        if c not in cells or z['panel']!=panel:continue
                        _,ids,raw=json.loads(line)
                        a=score(raw,'action' if c in ('Q4','Q7') else 'event',refs[panel][i],ids[-1] in (151645,151643))
                        assert (a[0],a[2],a[3])==(z['Y'],z['M'],z['extra']),(j,c,i)
                        dest=data[panel,arm,u['seed'],cells.index(c)]
                        assert i not in dest
                        dest[i]=a
        log('read',prefix,'cumulative scored',sum(map(len,data.values())))
    assert len(data)==470
    assert all(len(v)==len(refs[k[0]])for k,v in data.items())
    def rates(p,a,cs,m,drop=()):
        return np.array([100*np.mean([v[m] for c in cs for i,v in data[p,a,s,c].items() if i not in drop])for s in SEEDS])
    assert not sum(v[0]for (p,a,s,c),d in data.items() if a=='grammar'for i,v in d.items() if i in types)
    out=[]
    def compare(k,x,y):
        z=estimates(x-y)
        out.append(dict(contrast=k,left_pct=x.mean(),right_pct=y.mean(),pp=z[0],lo=z[1],hi=z[2]))
        log(k, np.round(z,5))
    for a in ('mixed','complete'):
        for subset,drop in [('all',()),('no_type',types)]:
            compare('grammar_minus_'+a+'_'+subset,rates('R','grammar',range(4),0,drop),rates('R',a,range(4),0,drop))
    paired=[]
    for c in range(6,10):
        def q(arm,k):return rates('Q',arm,[c-3],k)
        for seed in SEEDS:
            row=dict(cell=f'Q{c}',seed=seed,n=len(refs['Q']))
            for arm in ('complete','both'):
                obs=data['Q',arm,seed,c-3]
                for k,mode in enumerate(('raw','filtered')):
                    row[arm+'_'+mode]=sum(x[k] for x in obs.values())
            paired.append(row)
        base=q('complete',1)
        compare(f'Q{c}_filtered_Full_minus_raw_Full',base,q('complete',0))
        for idx,mode in enumerate(['raw','filtered']):
            compare(f'Q{c}_{mode}_Both_minus_filtered_Full',q('both',idx),base)
    save('filter_counts9.csv',paired)
    save('corrections9.csv',out)
    ix=np.random.default_rng(0).integers(0,10,(20000,10))
    ratios=[]
    for metric,cs,k in [('M',[0,1,2],2),('extra',[3,4],3)]:
        x,y=(rates('Q',a,cs,k)for a in ['sham','complete'])
        lo,hi=np.quantile(x[ix].mean(1)/y[ix].mean(1),[.025,.975])
        ratios.append(dict(metric=metric,ratio=x.mean()/y.mean(),lo=lo,hi=hi))
        log(ratios[-1])
    save('ratios9.csv',ratios)
def training():
    tok=Tokenizer.from_file(str(MODEL/'tokenizer.json'))
    def records(ids):
        text=tok.decode(ids,skip_special_tokens=False).rsplit('Previous actions:\n',1)[-1].split('\nChoose the next action.',1)[0]
        return [(s,json.loads(s))for l in text.splitlines() if l!='none' for s in [l.split('. ',1)[1]]]
    base=get(V7/'training')
    out=[]
    for s in SEEDS:
        v=get(V8/f'{s}.train')
        new=get(V8/f'{s}.plans');old=get(V7/f'{s}.plans')
        for a in ('mixed','insertion','both','sham'):
            ct=Counter()
            plan=(old if a=='mixed'else new)[a]
            assert len(plan)==6000
            for (i,k),(ii,h) in zip(plan,old['complete'],strict=True):
                assert i==ii
                x,b=base[i]['entries'][h];y,tgt=(base if a=='mixed' else v)[i]['entries'][k]
                assert b==tgt
                if x==y:continue
                ct['changed']+=1
                hk,ok=[{'a':'action','k':'kind'}[c]for c in h]
                ty=json.loads(tok.decode(b,skip_special_tokens=True))[ok]
                pairs=list(zip(records(x),records(y),strict=True))
                if a=='sham':
                    assert all(o==n for (_,o),(_,n)in pairs)
                    ct['spacing']+=any(txt!=json.dumps(z,ensure_ascii=False,separators=(',',':')) for _,(txt,z) in pairs)
                    ct['order']+=any(list(o)!=list(n)for (_,o),(_,n)in pairs)
                    ct['moved']+=any(next(iter(n))!=hk for _,(_,n)in pairs)
                d=[len(n)-len(o) for (_,o),(_,n)in pairs if o[hk]==ty]
                if d and max(d)<0:ct['deleted']+=1
                if d and min(d)>0:ct['inserted']+=1
                if d and min(d)<0<=max(d):ct['conflict']+=1
            out.append(dict(seed=s,arm=a,**{k:ct[k] for k in ['changed','spacing','order','moved','deleted','inserted','conflict']}))
        log('audited training schedules and targets',s)
    save('exposures9.csv',out)
    for a in ('mixed','insertion','both','sham'):
        log(a,{k:float(np.mean([r[k]for r in out if r['arm']==a]))for k in list(out[0])[2:]})
if __name__=='__main__':
    for stage,fn in [('replies',replies),('training',training)]:
        if len(sys.argv)==1 or stage in sys.argv[1:]:
            log('starting',stage)
            try:fn()
            except Exception:log('failure',stage);raise

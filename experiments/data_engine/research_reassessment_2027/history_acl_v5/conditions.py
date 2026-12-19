"""Read the train intersection only. Build counterfactual prompts without next-step labels."""
from common4 import *
import csv,re,itertools
from transformers import AutoTokenizer
tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
def enc(s):return tok.encode(s,add_special_tokens=False)
words={r['version']:r['sentence'] for r in csv.DictReader((W/'wording.csv').open()) if r['model']=='3B'}
words['syntax']='In your answer, substitute "{key}" for KEY.'
idx=read(B4/'N.index');xs=read(B4/'N.cases')
def create(i,cell,cond,records=None,text=None,folder='N',image=None,goal=None):
    if image is None:image=i
    x=(xs if folder=='N' else dx)[i].copy()
    if goal is not None:x['goal']=goal
    v=(idx if folder=='N' else di)[image]
    if records is not None:x['history']=records
    if text is None:text=render(x,cell)
    if cell[-1]=='n':text=text.replace('Read the following sentence carefully.','Read the following sentence very carefully.')
    if cond in words:text=text.rsplit('\n',1)[0]+'\n'+words[cond].format(key=KEYS[cell[2]])
    full=v['frame'].replace('V4_PLACEHOLDER',text)
    ids=enc(full)
    assert tok.decode(ids,skip_special_tokens=False,clean_up_tokenization_spaces=False)==full
    return dict(i=image,source=i,folder=folder,pixels=v['pixels'],sha=v['sha'],grid=v['grid'],cell=cell,cond=cond,donor=None,ids=ids,text=sha(full))
dx=[x for _,x in dev()];di=read(B4/'dev.index')
def store(name,items):
    assert items and max(len(x['ids']) for x in items)+96<=2048
    put(Q/name,dump(items),True);log(name,len(items))
def placebo(a):
    b=dict(a)
    for k,v in a.items():
        if k=='action':continue
        if k in ['x','y']: b[k]=float(re.sub('[1-9]','1',str(v)))
        else:
            t=len(enc(v))
            b[k]='?'+' ?'*(t-1) if t else ''
    return b
def controls():
    ds=list(rows(RR.parent/'second_dataset/gui_odyssey/common/records_eligible.jsonl'))
    byid={x['source_id']:x for x in ds};bypos={(x['episode_id'],x['step_id']):x for x in ds}
    assert len(bypos)==len(ds)
    pool=collections.defaultdict(list)
    for i,x in enumerate(xs):
        for a in x['history']:pool[a['action']].append((i,a))
    counts=collections.Counter()
    items=[];manifest=[]
    for i,x in enumerate(xs):
        v=byid[x['source_id']];h=x['history']
        assert h==v['history'][-3:]
        front=[bypos.get((v['episode_id'],j)) for j in range(v['step_id'])]
        full=[p['target'] for p in front if p]
        usable=all(front) and all(T.valid(a) for a in full) and full[-3:]==h
        manifest.append([i,v['step_id'],usable])
        if i>=128:continue
        def add(r,name,z='H',cell=None):
            m=create(i,cell or z+'aab',name,r)
            if len(m['ids'])+96>2048:counts[name+'-overflow']+=1;return
            items.append(m);counts[name]+=1
        for z in 'HT':
            for w in (1,2,3):add(h[-w:],z+str(w),z)
            if usable:add(full,z+'full',z)
            else:counts[z+'full-gap']+=1
            add(h[::-1],z+'rev',z)
            add(h[:-1][::-1]+h[-1:],z+'early',z)
            add(h,z+'role',cell=z+'aar')
            add(h,z+'neutral',cell=z+'aan')
            add(h,'syntax',z)
            a=create(i,z+'aab','L1')
            text=render(x,z+'aab')
            lines=text.split('\n')
            for j,act in enumerate(h):
                r=act if z=='H' else {'action':act['action']}
                lines[lines.index(f'{j+1}. '+T.dumps(r))]=f'{j+1}. '+' and '.join(k+' is '+T.dumps(val) for k,val in r.items())+'.'
            items.append(create(i,z+'aab',z+'prose',text='\n'.join(lines)))
            items.append(create(i,z+'aab',z+'event',text=render(x,z+'aab').replace('{"action":','{"event":')))
            p,q=items[-4],items[-5]
            assert len(p['ids'])==len(q['ids'])
        spoof=[placebo(a) for a in h]
        if all(len(enc(T.dumps(a)))==len(enc(T.dumps(b))) for a,b in zip(h,spoof)) and len(create(i,'Haab','mask',spoof)['ids'])==len(create(i,'Haab','L1')['ids']):add(spoof,'mask')
        else:counts['mask-length']+=1
        swapped=[next((b for j,b in pool[a['action']] if j!=i and b!=a),a) for a in h]
        add(swapped,'swapped')
        counts['swapped_noop']+=swapped==h
        counts['mask_noop']+=spoof==h
        counts['rev_noop']+=h[::-1]==h
        counts['early_noop']+=h[:-1][::-1]+h[-1:]==h
        counts['no_args']+=all(len(a)==1 for a in h)
    put(Q/'prefixes',manifest,True)
    put(W/'applicability.json',dict(counts=counts,total=len(manifest),reconstructible=sum(p[-1] for p in manifest),max_steps=max(p[1] for p in manifest)),True)
    store('controls',items)
    store('noveldev',[create(i,z+'ab','novel',text=render(x,z+'ab').replace('replace KEY with "action"','replace KEY with "event"'),folder='dev') for i,x in enumerate(dx) for z in ('D-','Ha','Hk')])
    store('empty',[create(i,z+'aab','empty',records=[],folder='dev') for i,x in enumerate(dx[:32]) for z in 'HT'])
    store('novel',[create(i,z+'ab','novel',text=render(x,z+'ab').replace('replace KEY with "action"','replace KEY with "event"')) for i,x in enumerate(xs[:128]) for z in ('D-','Ha','Hk','Ta','Tk')])
if __name__=='__main__':
    controls()
    for v in words:
        if v in ['syntax','L1']:continue
        store('w'+v,[create(i,c,v) for i in range(len(xs)) for c in matrix()])

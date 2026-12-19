from events import *
def positions(r,prefix):
    v=r['ids'];k=r['cell'][1]
    last=len(v)-1-v[::-1].index(enc('action')[0])
    assert last>len(v)-20
    sites=dict(bind=last,branch=len(v)+len(prefix)-1,wrong=last-4)
    if k!='-':
        starts=[i for i,t in enumerate(v[:last]) if t==enc(KEYS[k])[0] and tok.decode([v[i-1]]).endswith('{"') and tok.decode([v[i+1]])=='":"']
        a=starts[-1]
        end=next(i for i in range(a+2,last) if tok.decode([v[i]]).endswith('}\n') or tok.decode([v[i]]).endswith('}\n\n'))
        sites.update(key=a,kind=a+2,close=end)
    else:sites.update(key=last,kind=last,close=last)
    return sites
def decorate(r,typ,desc):
    p=enc('{"action":"'+typ)
    assert all(enc('{"action":"'+typ+s)[:len(p)]==p for s in ['"}','","'])
    v=r['ids']
    hist=enc('Previous actions:\n')
    loc=[i for i in range(len(v)) if v[i:i+len(hist)]==hist]
    h=sha(dump(v[loc[-1]:]+p)) if loc else None
    return dict(r,branch=p,sites=positions(r,p),meta=desc,typ=typ,suffix=h)
def patches(folder):
    cases=xs if folder=='N' else dx
    chosen=[i for i,x in enumerate(cases) if x['history']][:24 if folder=='N' else 20]
    conditions=[('T','click')] if folder!='N' else [('T','click'),('H','click'),('T','back'),('D','click')]
    items=[]
    for word in (['L1','E1'] if folder=='N' else ['L1']):
        for form,typ in conditions:
            for i in chosen:
                pair=[]
                for h in 'ak':
                    r=create(i,form+(h if form!='D' else '-')+'ab',word,folder=folder)
                    pair.append(decorate(r,typ,[word,form,typ,i,h]))
                assert len(pair[0]['ids'])==len(pair[1]['ids'])
                items.extend(pair)
    store('patch'+folder,items)
def local():
    items=[];ref=read(B4/'N.gold');pairs=groups()[:32];assert len(pairs)==32
    for g,(a,b) in enumerate(pairs):
        for form in 'TH':
            for action in ('click','type','scroll','back','ref'):
                for screen,goal,ctx in [(a,a,'00'),(a,b,'01'),(b,a,'10'),(b,b,'11')]:
                    if action=='ref' and screen!=goal:continue
                    typ=ref[xs[screen]['source_id']]['action'] if action=='ref' else action
                    for order,h in itertools.product([0,1],'ak'):
                        hist=xs[a]['history'][::1 if not order else -1]
                        r=create(a,form+h+'ab','L1',records=hist,image=screen,goal=xs[goal]['goal'])
                        items.append(decorate(r,typ,[g,form,action,ctx,order,h]))
    check=collections.defaultdict(set)
    for r in items:
        g,z,t,x,o,h=r['meta']
        check[g,z,r['typ'],o,h].add((r['suffix'],len(r['ids']),tuple(r['grid'])))
    assert all(len(k)==1 and next(iter(k))[0] for k in check.values())
    store('local',items)
def tree():
    v=tok.get_vocab()
    branches={}
    for j,lead in enumerate(['"','']):
        for k,tail in enumerate([r'\}\s*',r',\s*"?']):
            def decode(i):return tok.decode([i],skip_special_tokens=False,clean_up_tokenization_spaces=False)
            filt=[i for s,i in v.items() if ('}' in s if k==0 else ',' in s) and re.fullmatch(lead+r'\s*'+tail,decode(i))]
            branches[str(j)+str(k)]=sorted(filt)
    branches['quote']=enc('"')[0]
    assert 9207 in branches['00'] and 2198 in branches['01'] and 335 in branches['10']
    put(W/'events.json',branches,True)
if __name__=='__main__':
    tree();patches('dev');patches('N');local()

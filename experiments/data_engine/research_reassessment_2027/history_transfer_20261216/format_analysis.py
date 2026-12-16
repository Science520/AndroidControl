"""Post-hoc audit for the implications of type-only history. Keep all original scores."""
from stats import *
from report import table
def explain(ph):
    assert (N/('gate_A.json' if ph=='A' else 'transfer.json')).is_file()
    q,_=validated(ph)
    seeds=SEEDS if ph!='B9' else [0]
    c=ph[0];cases=get(J/f'{c}.cases');gold=get(J/f'{c}.gold')
    records=[];by_arm={};same=[]
    for a in ARMS:
        out=[]
        for s in seeds:
            col=[]
            for z in cases:
                sid=z['source_id']
                raw=q[key(0,a,sid),s,False]['raw']
                ok,t,_=classify(raw,gold[sid])
                argless=False
                if t=='invalid':
                    try:
                        p=json.loads(raw)
                        argless=type(p)==dict and list(p)==['action'] and p['action'] in ('type','open_app','click','scroll','long_press')
                    except ValueError:pass
                col.append((ok,t=='invalid',argless))
            out.append(col)
            k=np.array(col,int)
            records.append(dict(phase=ph,arm=a,seed=s,n=len(col),matches=int(k[:,0].sum()),invalid=int(k[:,1].sum()),action_key_only_invalid=int(k[:,2].sum())))
        by_arm[a]=np.array(out,int)
    deltas=[]
    for a,b in [('H','T'),('T','D'),('H','D'),('H','HR'),('T','TR')]:
        y,iy,_=np.moveaxis(by_arm[a],-1,0)
        z,iz,_=np.moveaxis(by_arm[b],-1,0)
        delta=y-z
        for typ,mask in [('both_valid',(iy+iz)==0),('left_invalid_only',iy>iz),('right_invalid_only',iz>iy),('both_invalid',iy+iz==2)]:
            x=estimate(delta*mask,draws(len(cases)))
            deltas.append(dict(phase=ph,comparison=a+'-'+b,stratum=typ,pairs=int(mask.sum()),net=x['net'],gains=x['wins'],losses=x['losses'],contribution_pp=x['pp'],low=x['lo'],high=x['hi']))
    for a,b in [('H','HR'),('T','TR')]:
        ids=[x['source_id'] for x in cases if arm_text(x['goal'],x['history'],a)==arm_text(x['goal'],x['history'],b)]
        diffs=sum(q[key(0,a,v),s,False]['raw']!=q[key(0,b,v),s,False]['raw'] for v in ids for s in seeds)
        same.append(dict(phase=ph,pair=a+'-'+b,same_input=len(ids),one_action=sum(len(x['history'])==1 for x in cases),comparisons=len(ids)*len(seeds),raw_disagreements=diffs))
    table(ph+'_invalid.csv',records)
    table(ph+'_accounting.csv',deltas)
    table(ph+'_unchanged.csv',same)
    log(ph,'format diagnostics',same)
if __name__=='__main__':explain(sys.argv[1])

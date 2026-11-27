"""Stability of the cross-fitted probe sufficiency labels across three probe seeds (CPU, reads the saved OOF arrays only)."""
import numpy as np, json, itertools, pathlib
H=pathlib.Path(__file__).resolve().parent
F={"0":"ladder_train_oof.npz","200":"ladder_train_oof_seedoff200.npz","300":"ladder_train_oof_seedoff300.npz"}
Z={k:np.load(H/v) for k,v in F.items()}
k0=Z["0"]["keep"]; assert all((z["keep"]==k0).all() for z in Z.values())
def cell(z):
    S,G,Hh,L=[z[a]==1 for a in("S","S_G","S_G_H3","S_L")]
    c=np.full(len(S),4); c[L]=3; c[Hh]=2; c[G]=1; c[S]=0; return c
out={"n":int(len(Z["0"]["S"])),"mean_correct":{},"pairwise":{}}
for k,z in Z.items(): out["mean_correct"][k]={a:round(float(z[a].mean()),4) for a in("S","S_G","S_G_H3","S_L")}; out.setdefault("cell_share",{})[k]=np.round(np.bincount(cell(z),minlength=5)/len(z["S"]),4).tolist()
def kappa(a,b):
    po=(a==b).mean(); pe=sum((a==v).mean()*(b==v).mean() for v in np.unique(np.concatenate([a,b]))); return round(float((po-pe)/(1-pe)),3)
for a,b in itertools.combinations(Z,2):
    r={}
    for f in("S","S_G","S_G_H3","S_L"): x,y=Z[a][f],Z[b][f]; r[f]={"agree":round(float((x==y).mean()),4),"kappa":kappa(x,y)}
    ca,cb=cell(Z[a]),cell(Z[b]); r["cell"]={"agree":round(float((ca==cb).mean()),4),"kappa":kappa(ca,cb)}
    da=(Z[a]["S"]==0)&(Z[a]["S_L"]==1); db=(Z[b]["S"]==0)&(Z[b]["S_L"]==1); r["decisive_LL"]={"agree":round(float((da==db).mean()),4),"kappa":kappa(da,db),"jaccard":round(float((da&db).sum()/(da|db).sum()),3)}
    out["pairwise"][f"{a}_vs_{b}"]=r
S=np.stack([z["S"] for z in Z.values()]); out["S_all3_agree"]=round(float((S.min(0)==S.max(0)).mean()),4)
C=np.stack([cell(z) for z in Z.values()]); out["cell_all3_agree"]=round(float(((C[0]==C[1])&(C[1]==C[2])).mean()),4)
json.dump(out,open(H/"ladder_label_stability.json","w"),indent=1); print(json.dumps(out))

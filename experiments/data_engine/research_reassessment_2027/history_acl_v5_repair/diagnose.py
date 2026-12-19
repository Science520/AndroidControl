"""Read-only attribution of v5 Gemma development failures. No new requests."""
import json, collections, hashlib
from pathlib import Path
from transformers import AutoTokenizer
from score4 import scored, gate
from common4 import dev, Q, W, V, read, digest

tok=AutoTokenizer.from_pretrained(Q/"net/gemma",local_files_only=True)
cases=[x for _,x in dev()]
gold=read(V.parent/"history_format_v2/private/C.gold")
positions=read(Q/"g/gate")
assert digest(Q/"g/gate")==read(W/"base_g.json")["binding"]["hashes"]["gate"]
report=[]
for name,job,seed in (("qgdev501-1","acl5_qgdev501_1_1",501),("gdev502-1","acl5_gdev502_1_0",502)):
    d=Q/name/job
    assert digest(d/"outputs")==read(d/"checked.json")["outputs"]
    rows=scored(d,Q/"g/gate",cases,gold,tok,{1,106})
    results=gate(rows)
    assert results==read(W/(job+".gate.json"))
    print("Original gates reproduced",seed,len(rows),"outputs",flush=True)
    outputs=[json.loads(json.loads(s)[-1]) for s in (d/"outputs").read_text().splitlines()]
    plan=read(Q/f"{seed}.plans")["dev"]
    for z in "DH":
        for k in "ak":
            key="action" if k=="a" else "kind"
            pairs=[(r,out) for r,out in zip(rows,outputs,strict=True) if r["cell"][0]==z and r["cell"][2]==k]
            click=[(r,y) for r,y in pairs if r["ref"]=="click"]
            match=[(r,y) for r,y in click if y.get(key)=="click"]
            points=collections.Counter((o["x"],o["y"]) for r,o in match if not r["I"])
            stats=dict(seed=seed,training_distinct=len(set(i for i,k0 in plan)),training_exposures=len(plan),
                       form=z,field=key,n=len(pairs),correct=sum(r["Y"] for r,o in pairs),
                       correct_type=sum(r["A"] for r,o in pairs),valid=sum(1-r["I"] for r,o in pairs),
                       ref_click=len(click),declared_click_on_ref_click=len(match),
                       correct_click=sum(r["Y"] for r,y in click),distinct_points=len(points),
                       most_common_point_count=max(points.values(),default=0),
                       fallback_x_half=sum(n for (x,y),n in points.items() if x==0.5))
            print(json.dumps(stats),flush=True)
            report.append(stats)
Path(__file__).with_name("gemma_gate.json").write_text(json.dumps(report,indent=2)+"\n")

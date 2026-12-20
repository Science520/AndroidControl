"""Verify full raw RGB, focus, reward, task state and UI matches independently."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import xml.etree.ElementTree as ET
from screen import CONTACT, EXPENSE, home_ready

HERE=Path(__file__).resolve().parent
EXPECTED=("ContactsAddContact","ContactsNewContactDraft","ExpenseAddSingle")


def verify(folder):
    records=[json.loads(s) for s in (folder/"events.jsonl").read_text().splitlines()]
    if records[-1].get("stage")!="summary" or records[-1].get("passed")!=3:
        raise ValueError("Expected all three tasks and successful teardown")
    report={}
    for name in EXPECTED:
        items=[r for r in records if r.get("task")==name]
        if [r["stage"] for r in items]!=["begin","initial","check","check","paired"]:
            raise ValueError(f"{name} incomplete")
        _,initial,a,b,paired=items
        arrays=[np.load(folder/f"{name}{i}.npy",allow_pickle=False) for i in range(2)]
        for idx,(row,pixels) in enumerate(zip([a,b],arrays,strict=True)):
            if not (pixels.shape==(2400,1080,3) and pixels.dtype==np.uint8 and
                    idx==row["attempt"] and row["focus"] is True and
                    hashlib.sha256(pixels.tobytes()).hexdigest()==row["screen"]):
                raise ValueError(f"{name} bad capture")
        delta=int(np.any(arrays[0]!=arrays[1],axis=2).sum())
        if not (delta==0==paired["changed"] and paired["ok"] is True and initial["reward"]==0
                and all(a[k]==b[k] for k in ["tree","db","screen","xml"])):
            raise ValueError(f"{name} failed restoration")
        pkg=CONTACT if name.startswith("Contacts") else EXPENSE
        for i,row in enumerate((a,b)):
            raw=(folder/f"{name}{i}.xml").read_bytes()
            if hashlib.sha256(raw).hexdigest()!=row["xml"] or not home_ready(pkg,ET.fromstring(raw)):
                raise ValueError(f"{name} incomplete home")
            first=np.load(folder/f"{name}{i}.first.npy",allow_pickle=False)
            if first.dtype!=np.uint8 or not np.array_equal(first,arrays[i]):
                raise ValueError(f"{name} unstable frame")
        report[name]=dict(changed=delta,initial_reward=initial["reward"],stable_frames_per_restore=2,
                          focus=True,screen=a["screen"],tree=a["tree"],xml=a["xml"],db=a["db"])
        print(name,"verified both 1080x2400 captures, no pixel differences",flush=True)
    return dict(run=folder.name,results=report,policy_episodes=0)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("folder",type=Path)
    args=p.parse_args()
    result=verify(args.folder)
    (HERE/"reset_summary.json").write_text(json.dumps(result,indent=2)+"\n")

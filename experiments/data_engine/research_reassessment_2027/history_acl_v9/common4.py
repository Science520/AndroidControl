from pathlib import Path
import sys
W=Path(__file__).resolve().parent
V=W.parent/'history_acl_v3'
sys.path.append(str(V))
from v3 import *
Q=W/'private'
SESSION4='ac-acl-v9-flow'
KEYS={'a':'action','k':'kind','e':'event'}
SYSTEM=T.SYSTEM.replace('"action":','"KEY":')
assert SYSTEM.count('"KEY"')==8
def rename(a,h):
    return {KEYS[h] if k=='action' else k:v for k,v in a.items()}
def render(x,cell,donor=None):
    z,h,o,t=cell
    lines=['Goal: '+x['goal']]
    hist=x['history'] if donor is None else donor['history']
    if z!='D':
        lines.append('Previous actions:')
        lines.extend([f'{j+1}. '+T.dumps(rename(a if z=='H' else dict(action=a['action']),h)) for j,a in enumerate(hist)] or ['none'])
    if t=='r':lines.append('The records above describe the past. Return a complete new action.')
    if t=='n':lines.append('The information above appears here. Read the following sentence carefully.')
    lines.append('Choose the next action.')
    k=KEYS[o]
    lines.append(f'In your answer, replace KEY with "{k}".' if t!='p' else f'Use "{k}" in place of KEY in the reply.')
    return '\n'.join(lines)
def matrix(t='b',gate=False):
    return [z+o+t for z in (['D-','Ha','Hk'] if gate else ['D-','Ha','Hk','Ta','Tk']) for o in 'ak']
def trainset():
    p=A/'data/train_subset.jsonl'
    assert digest(p)==read(A/'data/manifest.json')['files'][p.name]['sha256']
    x=list(rows(p))
    assert len(x)==len({u['source_id'] for u in x})==4000
    return [dict(u,sha=u['screenshot_sha256'],path=u['screenshot']) for u in x]
def dev():
    return sorted(enumerate(read(V.parent/'history_format_v2/private/C.cases')),key=lambda t:sha('v4dev'+t[1]['source_id']))[:200]
V4=W.parent/'history_acl_v4'
B4=V4/'private'
def base_path(which):
    return {'s':BASE,'q':BASE9,'g':Q/'net/gemma','t':Q/'net/tars'}[which]
def data_path(which):
    return B4 if which=='s' else Q/which

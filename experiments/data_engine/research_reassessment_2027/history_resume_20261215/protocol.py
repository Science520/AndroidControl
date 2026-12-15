"""Frozen AndroidControl interface. CPU import, no model loading."""
import ast
import hashlib
import json
import math
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RR = HERE.parent
A = RR/'lora'
C = RR/'cross_condition'
OLD = RR/'reassessment_20261215'
SEEDS = (20261125, 20261126, 20261127)
DECODE = dict(max_new_tokens=96, do_sample=False, use_cache=True)
PIXELS = dict(min_pixels=50176, max_pixels=351232)
REV = '66285546d2b821cf421d4f5eb2576359d3770cd3'
BASE = ROOT/'experiments/remote_a100/runtime/models/qwen25_vl_3b'/REV
INPUTS = {}
if not __debug__:
    raise RuntimeError('Assertions are required')

def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()

def record(p, expected=None):
    k = str(p.relative_to(ROOT))
    if k not in INPUTS:
        INPUTS[k] = digest(p)
    if expected is not None:
        assert INPUTS[k] == expected, k
    return INPUTS[k]

def get(p):
    record(p)
    return json.loads(p.read_bytes())

def rows(p):
    record(p)
    with p.open() as f:
        for line in f:
            yield json.loads(line)

def dump(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)

def save(p, x):
    content = json.dumps(x, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)+'\n'
    if p.exists():
        assert p.read_text() == content, f'Drift in {p.name}'
    else:
        with p.open('x') as f:
            f.write(content)

def archived(filename):
    """Load only pure constants, serialization and scoring from the pinned trainer."""
    p = A/filename
    record(p, get(OLD/'input_hashes.json')[str(p.relative_to(ROOT))])
    nodes = []
    for n in ast.parse(p.read_text()).body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') in ('dumps','SYSTEM','RADIUS','TYPES'):
            nodes.append(n)
        if isinstance(n, ast.FunctionDef) and n.name in ('user_text','strict','valid','score'):
            nodes.append(n)
    ns = dict(json=json,math=math)
    exec(compile(ast.Module(nodes, []),str(p),'exec'),ns)
    return SimpleNamespace(**ns)

T = archived('train_masked.py')
U = 'The action log is unavailable.'
R = 'Earlier actions occurred. Their details are unavailable.'
# A separate equal-length lexical contrast for confirmation.
U2 = 'Task status: unknown. Action details are unavailable.'
R2 = 'Task status: ongoing. Action details are unavailable.'
S2 = 'Task status: starting. Action details are unavailable.'
VALUES = dict(N='none',U=U,R=R,U2=U2,R2=R2,S2=S2)

def controller(progress, *, matched=True):
    if progress is True:
        return 'R2' if matched else 'R'
    if progress is False:
        return 'S2' if matched else 'N'
    if progress is None:
        return 'U'
    raise ValueError('progress must be True, False, or None')

def prompt(goal, arm, history=None):
    """Only the log arms accept actions. No target, AX or step instruction input."""
    if arm not in ('I2','F','Full') and history is not None:
        raise ValueError('withheld log')
    if arm == 'D':
        return f'Goal: {goal}\nChoose the next action.'
    if arm == 'I2':
        assert history is not None
        return T.user_text(dict(history=history,goal=goal),'goal_history')
    if arm in ('F','Full'):
        assert history and (arm=='Full' or len(history)<=3)
        content = 'Earlier actions occurred.'
        content += '\n' + '\n'.join(f'{j}. {T.dumps(a)}' for j,a in enumerate(history,1))
    else:
        content = VALUES[arm]
    return f'Goal: {goal}\nPrevious actions:\n{content}\nChoose the next action.'

def parse(raw):
    try:
        return T.strict(raw)
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
        return {}

def classify(raw, target):
    p = parse(raw)
    ok = bool(p) and T.score(p,target)[1]
    return ok, p.get('action','invalid'), p.get('app_name','').strip().casefold()

def key(seed, arm, sid):
    return sha(f'{seed}|{arm}|{sid}')

def to_unit(raw):
    """Separate 0..1000 integer-interface sensitivity for a future model only."""
    def unique(items):
        assert len(items)==len(dict(items))
        return dict(items)
    try:
        p = json.loads(raw,object_pairs_hook=unique)
        if p['action'] in ('click','long_press'):
            for k in ('x','y'):
                if type(p[k]) is not int or not 0<=p[k]<=1000:
                    return {}
                p[k] /= 1000
        return parse(T.dumps(p))
    except (AssertionError,ValueError,TypeError,KeyError):
        return {}


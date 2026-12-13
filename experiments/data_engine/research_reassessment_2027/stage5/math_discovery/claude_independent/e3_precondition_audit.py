"""E3 (CPU, existing AX trees, demonstrations only). How often do recorded human actions satisfy simple hard
preconditions read from the accessibility forest at the same step? Every demonstrated action is (approximately)
admissible, so the rejection rate of a precondition check on demonstrations is an empirical false-rejection rate
of that check used as a hard veto. AX is used only here, as a gate-side signal; no policy sees it.
Click/long_press preconditions: P1 some visible node contains the point; P2 some visible containing node (self or
ancestor, since ancestors contain the point) is clickable/long-clickable; P3 that node is enabled; P4 the point is
not inside a higher-layer window whose deepest containing node is non-clickable (occlusion proxy).
Typing preconditions: T1 a focused editable node exists; T2 an editable node exists at all."""
import sys,json,gzip,collections,pathlib
AXD=pathlib.Path(__file__).resolve().parents[2]/'accessibility_tree'
sys.path.insert(0,str(AXD))
from android_env.proto.a11y.android_accessibility_forest_pb2 import AndroidAccessibilityForest as Forest
DATA=pathlib.Path(__file__).resolve().parents[4]/'data/android_control'
acts={}
for p in sorted(DATA.glob('*.jsonl')):
    for line in p.open():
        r=json.loads(line)
        if r['split'] in ('train','validation'): acts[(r['episode_id'],r['step_id'])]=r['action']
def inside(b,x,y): return b.left<=x<b.right and b.top<=y<b.bottom
C=collections.Counter(); T=collections.Counter()
for index in sorted(AXD.glob('*00020.jsonl')):
    with gzip.open(index.with_suffix('.trees.pb.gz'),'rb') as fh:
        for line in index.open():
            r=json.loads(line); b=fh.read(r['length'])
            a=acts.get((r['episode'],int(r['step'])))
            if a is None: continue
            k=a['action_type']
            if k not in ('click','long_press','input_text'): continue
            f=Forest.FromString(b)
            if not f.windows: (C if k!='input_text' else T)['no_windows']+=1; continue
            if k=='input_text':
                nodes=[n for w in f.windows for n in w.tree.nodes]
                T['n']+=1; T['T1_focused_editable']+=any(n.is_editable and n.is_focused for n in nodes)
                T['T2_any_editable']+=any(n.is_editable for n in nodes)
                continue
            x,y=a['x'],a['y']; C['n']+=1
            app=[w for w in f.windows if w.window_type!=2]  # exclude keyboard (input method)
            hits=[(w,n) for w in f.windows for n in w.tree.nodes if n.is_visible_to_user and inside(n.bounds_in_screen,x,y)]
            p1=bool(hits); cl=[(w,n) for w,n in hits if n.is_clickable or n.is_long_clickable or n.is_checkable]
            p2=bool(cl); p3=any(n.is_enabled for w,n in cl)
            # occlusion proxy: topmost (max layer) window containing the point
            ws=[w for w in f.windows if inside(w.bounds_in_screen,x,y)]
            p4=True
            if ws:
                top=max(ws,key=lambda w:w.layer)
                th=[n for w,n in hits if w is top]
                if th:
                    deepest=max(th,key=lambda n:n.depth)
                    p4=any((n.is_clickable or n.is_long_clickable or n.is_checkable) for n in th)
            C['P1_exists_visible']+=p1; C['P2_clickable']+=p2; C['P3_enabled']+=p2 and p3; C['P4_top_window_clickable']+=p4
            C['all_P1_P4']+=p1 and p2 and p3 and p4
            C['in_keyboard_window']+=any(w.window_type==2 for w in ws)
    print(index.name,dict(C),dict(T),flush=True)
out={'click_like':dict(C),'typing':dict(T)}
out['rates']={k:round(v/C['n'],4) for k,v in C.items() if k!='n'}|{k:round(v/T['n'],4) for k,v in T.items() if k!='n'}
pathlib.Path('e3_precondition_audit.json').write_text(json.dumps(out,indent=1)); print(json.dumps(out,indent=1))

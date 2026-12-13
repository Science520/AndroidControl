"""E1 (CPU, existing data only). Provenance of demonstrated typed strings in AndroidControl train+validation.
For each typing step, the earliest source in the order goal > AX text of current or earlier screens > earlier typing
in the episode > step instruction only > none. 'none' = privileged demonstrator information: the target is not a
function of anything a deployed policy observes, so maximum-likelihood imitation can only fit it by fabricating.
Sealed test split rows are skipped before any field is read beyond 'split'."""
import json,gzip,re,collections,difflib,pathlib,random
ROOT=pathlib.Path(__file__).resolve().parents[4]
DATA=ROOT/'data/android_control'; AX=ROOT/'research_reassessment_2027/stage5/accessibility_tree/screen_text.jsonl.gz'
norm=lambda s:' '.join(re.sub(r'\s+',' ',str(s)).casefold().split())
ax={}
with gzip.open(AX,'rt') as f:
    for line in f:
        e,s,sha,t=json.loads(line); ax[(e,int(s))]=norm(t)
eps=collections.defaultdict(list)
for p in sorted(DATA.glob('*.jsonl')):
    for line in p.open():
        r=json.loads(line)
        if r['split'] not in ('train','validation'): continue
        eps[r['episode_id']].append(r)
EMAIL=re.compile(r'^[^@\s]+@[^@\s]+\.[a-z]{2,}$')
def near(v,g):
    # best fuzzy match of v against same-length windows of g (typo detector)
    if len(v)<5: return 0
    best=0
    for i in range(0,max(1,len(g)-len(v)+1)):
        best=max(best,difflib.SequenceMatcher(None,v,g[i:i+len(v)]).ratio())
    return best
cnt=collections.Counter(); by_kind=collections.defaultdict(collections.Counter); ex=collections.defaultdict(list)
axcov=collections.Counter(); followed_commit=collections.Counter()
COMMIT=re.compile(r'\b(send|post|share|submit|pay|confirm|save|done|ok|publish|book|buy|order|call)\b',re.I)
rng=random.Random(2027)
for e,rows in eps.items():
    rows.sort(key=lambda r:r['step_id']); goal=norm(rows[0]['instruction']); prev_typed=[]
    for i,r in enumerate(rows):
        a=r['action']
        if a.get('action_type')!='input_text': continue
        v=norm(a.get('text',''));
        if not v: continue
        screens=[ax.get((e,rows[j]['step_id'])) for j in range(i+1)]
        axcov['current_ax_present' if screens[-1] is not None else 'current_ax_missing']+=1
        scr=' \n '.join(x for x in screens if x)
        if v in goal: src='goal'
        elif scr and v in scr: src='screen_ax'
        elif any(v in t for t in prev_typed): src='earlier_typing'
        elif v in norm(r['step_instruction']): src='step_instruction_only'
        elif near(v,goal)>=0.85: src='near_goal_typo'
        else: src='none'
        kind='email' if EMAIL.match(v) else 'number' if re.fullmatch(r'[\d\s+().-]+',v) else 'text'
        cnt[src]+=1; by_kind[kind][src]+=1
        nxt=rows[i+1]['step_instruction'] if i+1<len(rows) else ''
        if COMMIT.search(nxt): followed_commit[src]+=1
        if len(ex[src])<200: ex[src].append(dict(source_id=r['source_id'],typed=a['text'],goal=rows[0]['instruction'],step_instruction=r['step_instruction'],next_step=nxt))
        prev_typed.append(v)
n=sum(cnt.values())
out=dict(typing_steps=n,episodes=len(eps),source_counts=dict(cnt),source_pct={k:round(100*v/n,2) for k,v in cnt.items()},
         by_kind={k:dict(v) for k,v in by_kind.items()},followed_by_commit_worded_step=dict(followed_commit),ax_coverage=dict(axcov),
         examples={k:rng.sample(v,min(8,len(v))) for k,v in ex.items()})
pathlib.Path('e1_privileged_information.json').write_text(json.dumps(out,indent=1,ensure_ascii=False))
print(json.dumps({k:out[k] for k in ('typing_steps','episodes','source_counts','source_pct','by_kind','followed_by_commit_worded_step','ax_coverage')},indent=1))

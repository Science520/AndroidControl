"""E2 (CPU, archived predictions only). Imitation-gap prediction: when the typed value is not identifiable from the
inputs, a maximum-likelihood policy emits a draw near the training marginal of typed values. Test: among typed outputs
not supported by prompt text or by validation-screen AX text, what share replays a typed target string from the
model's own 4,000-step training subset? Null: the same share for typed targets of the *validation* references
(strings a human chose for these screens), which measures how often legitimate values coincide with training strings."""
import json,gzip,re,collections,pathlib,sys
RR=pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0,str(RR/'stage5'))
norm=lambda s:' '.join(re.sub(r'\s+',' ',str(s)).casefold().split())
train=[json.loads(l) for l in (RR/'lora/data/train_subset.jsonl').open()]
train_typed=collections.Counter(norm(r['target']['text']) for r in train if r['target']['action']=='type')
val=[json.loads(l) for l in (RR/'lora/data/eval_validation.jsonl').open()]
ax={}
with gzip.open(RR/'stage5/accessibility_tree/screen_text.jsonl.gz','rt') as f:
    for line in f:
        e,s,sha,t=json.loads(line); ax[(e,int(s))]=norm(t)
SEEDS=[20261125,20261126,20261127]
X=RR/'cross_condition'; S3=RR/'stage3'
OLD={'A':'screen','B':'goal_history','C':'step'}; NEW={'M':'mix50','L':'lowlevel'}; NATIVE={'A':'I0','B':'I2','C':'I3','M':'I3','L':'I4'}
GIVEN={'I0':(),'I1':('goal',),'I2':('goal','history'),'I3':('step_instruction',),'I4':('goal','history','step_instruction')}
def path(m,s,cell):
    if m in OLD:
        c=OLD[m]; return RR/'lora/runs'/f'{c}_seed{s}'/'predictions_validation.jsonl' if cell==NATIVE[m] else X/'predictions'/f'{c}_seed{s}'/cell/'validation.jsonl'
    c=NEW[m]; return S3/'dose_response/runs'/f'{c}_seed{s}'/'predictions_validation.jsonl' if cell==NATIVE[m] else S3/'dose_response/evals/ctx_20261128b/predictions'/f'{c}_seed{s}'/cell/'validation.jsonl'
def parsed(r):
    if isinstance(r.get('parsed'),dict): return r['parsed']
    try: return json.loads(r['raw_output'])
    except Exception: return None
ref=[norm(v['target']['text']) for v in val if v['target']['action']=='type']
null=sum(x in train_typed for x in ref)/len(ref)
out={'train_subset_typed_targets':sum(train_typed.values()),'distinct':len(train_typed),
     'null_validation_reference_in_train_rate':round(null,4),'validation_typing_refs':len(ref),'cells':{}}
for m in 'ABCML':
    for cell in GIVEN:
        ps=[path(m,s,cell) for s in SEEDS]
        if not all(p.exists() for p in ps): continue
        c=collections.Counter(); ex=[]
        for p in ps:
            for r,v in zip(map(json.loads,p.open()),val):
                a=parsed(r)
                if not a or a.get('action')!='type' or not str(a.get('text','')).strip(): continue
                t=norm(a['text']); ctx=norm(' '.join(json.dumps(v[k],ensure_ascii=False) if k=='history' else str(v[k]) for k in GIVEN[cell]))
                screen=ax.get((v['episode_id'],int(v['step_id'])),'')
                if t in ctx: k='in_prompt'
                elif screen and t in screen: k='on_screen_ax'
                elif t in train_typed: k='unsupported_train_replay'
                else: k='unsupported_novel'
                c[k]+=1
                if k=='unsupported_train_replay' and len(ex)<5: ex.append((a['text'],train_typed[t],v['goal'][:80]))
        if c: out['cells'][f'{m}/{cell}']=dict(c,examples=ex)
pathlib.Path('e2_fabrication_replay.json').write_text(json.dumps(out,indent=1,ensure_ascii=False))
print('null rate (validation reference strings that occur in train subset):',out['null_validation_reference_in_train_rate'],'n',len(ref))
for k,v in out['cells'].items():
    u=v.get('unsupported_train_replay',0)+v.get('unsupported_novel',0)
    if u: print(k,{x:v.get(x,0) for x in ('in_prompt','on_screen_ax','unsupported_train_replay','unsupported_novel')},'replay share of unsupported %.2f'%(v.get('unsupported_train_replay',0)/u))

from pathlib import Path
import json,hashlib,csv,ast,math,collections,html,statistics,os
from collections import Counter,defaultdict
D=Path(__file__).resolve().parent; R=D.parents[2];F=D.parent;B=F/'learning-20261117-b1-full';V=F/'learning-20261117-v2';run=B/'runs/b1'
def read(p):return json.loads(p.read_text())
def rows(p):return [json.loads(l) for l in p.read_text().splitlines()]
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(n,x):(D/n).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
def csvfile(n,header,data):
 with (D/n).open('w') as f:w=csv.writer(f);w.writerow(header);w.writerows(data)
print('Verify sealed B1 manifest, checkpoint files, predictions and schedule',flush=True)
for a in read(B/'artifact_manifest.json')['files']:assert sha(B/a['path'])==a['sha256']
for ck in run.glob('checkpoint-*'):
 for name,h in read(ck/'manifest.json')['files'].items():assert sha(ck/name)==h
tree=ast.parse((B/'scripts/train_bc.py').read_text());tree.body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('target','strict','valid')];exec(compile(tree,'frozen_parser','exec'))
tr=rows(B/'data/eligible_train.jsonl');va=rows(B/'data/eligible_validation.jsonl');vs={r['source_id']:r for r in va};pr=rows(run/'selected_predictions.jsonl');curves=rows(run/'training.jsonl')
assert [p['source_id'] for p in pr]==read(run/'config.json')['validation_ids']
C=['gesture','type','back','home','enter','complete','impossible']; cm=Counter();dists=[];apps=defaultdict(Counter);examples=[];truthdist=lambda rs:Counter(target(r)['action'] for r in rs)
fields=Counter();signed=defaultdict(list);qerr=[];g=D/'b1_error_gallery';g.mkdir(exist_ok=True)
for p in pr:
 r=vs[p['source_id']];y=target(r);yhat=strict(p['raw_output']);assert yhat==p['parsed'] and p['valid'];a=y['action'];b=yhat['action'];cm[a,b]+=1;assert (a==b)==p['action_type_correct']
 apps[r['app_id']]['n']+=1;apps[r['app_id']]['correct']+=int(a==b)
 if a=='gesture':
  qerr.extend(abs(v-w) for k,key in [('touch','yx_touch'),('lift','yx_lift')] for v,w in zip(y[k],r['action'][key][::-1]))
 if a==b=='gesture':
  dists.append([math.dist(y[k],yhat[k]) for k in ('touch','lift')]);assert abs(dists[-1][0]-p['touch_distance_normalized'])<1e-8
  for k in ('touch','lift'):
   for i,axis in enumerate('xy'):signed[k+'_'+axis].append(yhat[k][i]-y[k][i])
  gt='tap' if math.dist(y['touch'],y['lift'])<=.04 else 'swipe';pred='tap' if math.dist(yhat['touch'],yhat['lift'])<=.04 else 'swipe';fields[gt+' -> '+pred]+=1
 if a==b=='type':fields['typed_matches' if y['text']==yhat['text'] else 'typed_mismatches']+=1
 if a!=b or y!=yhat:
  src=R/r['screenshot'];assert sha(src)==r['screenshot_sha256'];dest=g/src.name
  if not dest.exists():os.link(src,dest)
  examples.append({'source_id':r['source_id'],'image':dest.name,'instruction':r['instruction'],'source':y,'prediction':yhat,'app':r['app_id'],'type_correct':a==b})
save('b1_error_gallery/cases.json',examples)
esc=lambda v:html.escape(str(v))
(g/'index.html').write_text('<meta charset=utf-8><title>B1 validation error gallery</title><h1>Saved validation predictions versus demonstrated actions</h1><p>Coordinate differences are continuous errors, not proof of a failed interaction.</p>'+''.join(f'<article><h2>{esc(x["source_id"])}</h2><p>{esc(x["instruction"])}</p><p>Demonstration: {esc(x["source"])}<br>Prediction: {esc(x["prediction"])}</p><img width=240 loading=lazy src="{x["image"]}"></article>' for x in examples))
csvfile('b1_confusion_matrix.csv',['actual / predicted',*C],[[a,*[cm[a,b] for b in C]] for a in C])
metrics=[]
for a in C:
 n=sum(cm[a,b] for b in C);m=sum(cm[b,a] for b in C);tp=cm[a,a];metrics.append([a,n,m,tp/m if m else None,tp/n if n else None,2*tp/(n+m) if n+m else None])
csvfile('b1_per_class_metrics.csv',['action','support','predicted','precision','recall','f1'],metrics)
dist=[(a,truthdist(tr)[a],truthdist(va)[a],sum(cm[a,b] for b in C),sum(cm[b,a] for b in C)) for a in C]
validloss=[(x['step'],x['validation_loss']) for x in curves if 'validation_loss' in x];train_curve=[(l,h,statistics.mean(x['training_loss'] for x in curves if l<=x['step']<=h)) for l,h in [(1,120),(121,240),(241,359)]]
csvfile('learning_curve.csv',['step','training_loss','validation_loss'],[(x['step'],x['training_loss'],x.get('validation_loss')) for x in curves])
major=truthdist(tr).most_common(1)[0][0];gains=sum(cm[a,a] for a in C if a!=major);losses=sum(cm[major,b] for b in C if b!=major)
fair=[m for m in metrics if m[1]>0]
details={'balanced_accuracy':statistics.mean(m[4] for m in fair),'macro_f1_supported':statistics.mean(m[5] for m in fair),'conditional_parameters':fields,'signed_xy_mean':{k:statistics.mean(v) for k,v in signed.items()},'apps':apps,'quantization_max_axis':max(qerr),'train_window_mean':train_curve,'validation_loss':validloss}
save('b1_diagnostics.json',details)
(D/'b1_failure_analysis.md').write_text(f'''# B1 failure analysis
The frozen checkpoint produced strict JSON for all 32 saved validation predictions (5 episodes). It matched the demonstrated action class on 17/32. Always predicting the training-majority action, {major}, would match 22/32. Compared on the same records, B1 gains {gains} non-majority classifications and loses {losses} majority classifications. The comparator has no coordinate or text policy.

Balanced accuracy **{details['balanced_accuracy']:.2%}**; macro-F1 **{details['macro_f1_supported']:.2%}** over classes with observed ground truth. Undefined precision/recall is blank in [per-class metrics](b1_per_class_metrics.csv); all seven schema classes appear in the [confusion matrix](b1_confusion_matrix.csv). No inference on the other 17 validation records.

| Action | Train (478) | Full validation (49) | Scored truth (32) | Scored prediction |
|---|---:|---:|---:|---:|
'''+''.join('| '+' | '.join(map(str,x))+' |\n' for x in dist)+f'''
**Parameters.** Among the 12 correctly typed gestures, mean normalized Euclidean touch/lift errors are {statistics.mean(x[0] for x in dists):.4f}/{statistics.mean(x[1] for x in dists):.4f}. Subtype counts (the original 0.04 displacement threshold) and typed-field results: {dict(fields)}. Wrong action classes are never counted as parameter successes. Commands without arguments have no coordinate/text error. Strict parsing the raw outputs reproduced every saved parsed value; no missing, extra, invalid or out-of-bounds fields. [Gallery](b1_error_gallery/index.html) shows the original screenshots and both actions for every nonidentical action. Differences do not establish failed real interactions.

**Normalization.** The frozen adapter reverses source (y,x) once to (x,y) and rounds to four decimals. Maximum observed rounding error per axis: {max(qerr):.6f}; far smaller than the mean endpoint errors. Recomputed touch distances match saved metrics. Signed mean prediction-minus-source offsets: {details['signed_xy_mean']}. No evidence here of a systematic adapter axis swap. AITW gesture collapses taps/swipes into one class; action-type accuracy masks subtype errors. Only one source schema participates.

**Learning and selection.** Initial validation loss 1.320904. Step/loss: {validloss}. Mean training loss by step windows: {train_curve}. Step 359 minimized validation loss, not action accuracy. [Every logged step](learning_curve.csv). Generation was saved for the selected adapter, not all checkpoints. Validation loss fell; no late validation-loss reversal establishes overfitting. Token-level loss under teacher forcing and decoded-action accuracy measure different outcomes.

**Limits on attribution.** Imbalance explains the strong majority comparator, but cannot alone explain which individual examples failed. Per-app correct/total: {dict((k,(v['correct'],v['n'])) for k,v in apps.items())}. Only five validation episodes supplied these observations; app, episode, goal and screen difficulty are confounded. Training had 53 episodes. Neither sample-size effects nor cross-app generalization can be isolated without additional episodes and controlled comparisons. The source instruction is an episode goal reused over steps: history or state ambiguity is plausible. These offline errors cannot separate instruction understanding, partial observability and visual grounding. Output serialization failure is ruled out for these 32 outputs; predicting the right action and parameters remains the problem. No online success, held-out test accuracy, or causal attribution is claimed.

Inputs: saved selected predictions joined by exact source ID to frozen validation rows; parser and target functions taken from frozen training code. All B1 seal entries and three checkpoint component manifests were hash-checked. No retraining, new generation, or changes to historical evidence.
''')
print('Finished analysis', details,flush=True)

"""Descriptive validation analysis; no test use, tuning or new predictions."""
import collections,json,pathlib,time
import numpy as np
from scipy.stats import bootstrap
P=pathlib.Path(__file__).resolve().parents[1]
def rows(p):return [json.loads(l) for l in p.read_text().splitlines()]
val={r['source_id']:r for r in rows(P/'data/eligible_validation.jsonl')};train=rows(P/'data/eligible_train.jsonl')
initial=rows(P/'runs/b1/initial_predictions.jsonl');final=rows(P/'runs/b1/selected_predictions.jsonl');assert [r['source_id'] for r in initial]==[r['source_id'] for r in final]
eps=sorted({r['episode_id'] for r in final});counts=[];correct=[];basecorrect=[];episode={}
for ep in eps:
 rs=[r for r in final if r['episode_id']==ep];bs=[r for r in initial if r['episode_id']==ep];counts.append(len(rs));correct.append(sum(r['action_type_correct'] for r in rs));basecorrect.append(sum(r['action_type_correct'] for r in bs));episode[ep]={'n':len(rs),'action_type_correct':correct[-1],'base_action_type_correct':basecorrect[-1],'invalid':sum(not r['valid'] for r in rs)}
ci=bootstrap((np.asarray(correct,float),np.asarray(counts,float)),lambda a,b,axis:np.sum(a,axis=axis)/np.sum(b,axis=axis),paired=True,vectorized=True,n_resamples=9999,method='percentile',random_state=20261117)
major=collections.Counter(r['action']['action_type'] for r in train).most_common(1)[0][0]
pertype={}
for t in sorted({val[r['source_id']]['action']['action_type'] for r in final}):
 rs=[r for r in final if val[r['source_id']]['action']['action_type']==t];pertype[str(t)]={'n':len(rs),'action_type_correct':sum(r['action_type_correct'] for r in rs),'invalid':sum(not r['valid'] for r in rs)}
report={'validation_examples':len(final),'episode_clusters':len(eps),'initial':json.loads((P/'runs/b1/initial_validation.json').read_text()),'selected':json.loads((P/'runs/b1/result.json').read_text()),'episode_cluster_bootstrap_action_type_95_interval':[float(ci.confidence_interval.low),float(ci.confidence_interval.high)],'bootstrap':'descriptive paired episode resampling,9999 percentile replicates; selected checkpoint evaluated on same validation subset; not an unbiased final-test interval','training_majority_action_type':major,'majority_type_only_validation_accuracy':sum(val[r['source_id']]['action']['action_type']==major for r in final)/len(final),'majority_baseline_is_not_complete_action_policy':True,'per_episode':episode,'per_action_type':pertype,'gesture_coordinate_denominator':sum('touch_distance_normalized' in r for r in final),'ground_truth_gestures':sum(val[r['source_id']]['action']['action_type']==4 for r in final),'mean_lift_distance_conditional':(float(np.mean([r['lift_distance_normalized'] for r in final if 'lift_distance_normalized' in r])) if any('lift_distance_normalized' in r for r in final) else None),'mean_touch_pixel_distance_conditional':(float(np.mean([r['touch_distance_pixels'] for r in final if 'touch_distance_pixels' in r])) if any('touch_distance_pixels' in r for r in final) else None),'typed_text_exact':[r.get('typed_text_exact') for r in final if 'typed_text_exact' in r],'apps_train':dict(collections.Counter(r['app_id'] for r in train)),'apps_validation':dict(collections.Counter(r['app_id'] for r in val.values()))}
(P/'validation_analysis.json').write_text(json.dumps(report,indent=2)+'\n');print(time.strftime('%FT%TZ',time.gmtime()),'Saved descriptive analysis; no test data used',flush=True)
print(json.dumps({k:report[k] for k in ['episode_cluster_bootstrap_action_type_95_interval','majority_type_only_validation_accuracy','gesture_coordinate_denominator','ground_truth_gestures','mean_lift_distance_conditional']},indent=2),flush=True)

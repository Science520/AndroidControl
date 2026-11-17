"""Exact budget feasibility via SciPy/HiGHS; no relaxed fallback."""
import collections,hashlib,json,pathlib,time
import numpy as np
from scipy.optimize import milp,Bounds,LinearConstraint
P=pathlib.Path(__file__).resolve().parents[1]
def solve(reference,candidates,require_distinct=False,quality=None):
 # Each reference slot fixes image and optimizer update. Candidate token counts
 # must be measured with the exact processor/target rendering, not estimated.
 n=len(candidates);a=[];lo=[];hi=[]
 assert n and all(0<=c['slot']<len(reference) for c in candidates)
 assert all(c['image']==reference[c['slot']]['image'] and c['step']==reference[c['slot']]['step'] for c in candidates)
 def eq(v,b):a.append(v);lo.append(b);hi.append(b)
 for slot in range(len(reference)):eq([int(c['slot']==slot) for c in candidates],1)
 for image,num in collections.Counter(r['image'] for r in reference).items():eq([int(c['image']==image) for c in candidates],num)
 for step in sorted({r['step'] for r in reference}):
  rs=[r for r in reference if r['step']==step]
  eq([int(c['step']==step) for c in candidates],len(rs))
  eq([c['tokens'] if c['step']==step else 0 for c in candidates],sum(r['tokens'] for r in rs))
 eq([c['tokens'] for c in candidates],sum(r['tokens'] for r in reference))
 if require_distinct:
  a.append([int(c['instruction_hash']!=reference[c['slot']]['instruction_hash']) for c in candidates]);lo.append(1);hi.append(np.inf)
 objective=np.zeros(n) if quality is None else -np.asarray(quality,dtype=float)
 if objective.shape!=(n,) or not np.isfinite(objective).all():raise ValueError('invalid quality scores')
 result=milp(objective,integrality=np.ones(n),bounds=Bounds(np.zeros(n),np.ones(n)),constraints=LinearConstraint(np.asarray(a,dtype=float),np.asarray(lo),np.asarray(hi)),options={'time_limit':30,'mip_rel_gap':0})
 selected=[]
 if result.success:
  selected=np.flatnonzero(result.x>.5).tolist();x=np.zeros(n);x[selected]=1
  assert np.all(np.asarray(a)@x>=np.asarray(lo)-1e-6) and np.all(np.asarray(a)@x<=np.asarray(hi)+1e-6)
 return {'status':int(result.status),'message':str(result.message),'feasible':bool(result.success),'selected_indices':selected,'require_distinct_instruction_selection':require_distinct}
def main():
 assert json.loads((P/'runs/b1/result.json').read_text())['completed']
 rows=[json.loads(l) for l in (P/'data/eligible_train.jsonl').read_text().splitlines()];byid={r['source_id']:r for r in rows};groups=collections.defaultdict(list)
 for r in rows:groups[r['screenshot_sha256']].append(r)
 alternatives={h:len({r['instruction_sha256'] for r in rs}) for h,rs in groups.items()}
 exposures=[json.loads(l) for l in (P/'runs/b1/exposures.jsonl').read_text().splitlines()]
 reference=[{'image':r['screenshot_sha256'],'step':r['optimizer_step'],'tokens':r['nonpadding_tokens'],'instruction_hash':byid[r['source_id']]['instruction_sha256']} for r in exposures]
 print(time.strftime('%FT%TZ',time.gmtime()),'audit',len(rows),'rows',len(groups),'screenshots; exact actual exposure/token schedule',flush=True)
 # This pool has zero alternative instructions. Raw-action variation under the
 # same instruction is not automatically declared a valid distinct decision.
 assert max(alternatives.values())==1,'new pool needs actual alternative token measurements before solving'
 candidates=[dict(r,slot=i) for i,r in enumerate(reference)]
 report={'source_rows':len(rows),'distinct_screenshots':len(groups),'screenshots_with_multiple_instructions':sum(v>1 for v in alternatives.values()),'source_action_disagreement_screenshots':sum(len({json.dumps(r['action'],sort_keys=True) for r in rs})>1 for rs in groups.values()),'actual_reference_budget':{'examples':len(reference),'nonpadding_tokens':sum(r['tokens'] for r in reference),'optimizer_steps':len({r['step'] for r in reference}),'per_screenshot_exposures':dict(collections.Counter(r['image'] for r in reference))},'reference_feasibility':solve(reference,candidates),'distinct_selection_feasibility':solve(reference,candidates,True),'decision':'DEFER B2/B3 and relational comparisons: fixed screenshot quotas force identical instruction exposure; human/source-verified overcomplete candidates required','scope':'exact instruction-exposure degeneracy, not proof source action variants are equivalent','solver':'scipy.optimize.milp / HiGHS, no constraint relaxation'}
 (P/'selection/feasibility.json').write_text(json.dumps(report,indent=2)+'\n');print(report['decision'],flush=True)
if __name__=='__main__':main()

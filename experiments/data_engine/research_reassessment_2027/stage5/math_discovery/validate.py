"""Run from math_discovery. Synthetic mechanisms only."""
import json,itertools,math,collections
from pathlib import Path
names=['root provenance','paired sensitivity','inspection','Markov filter','temporal guard','robust loss']
cases=[]
def check(id,label,x,got,want):
 assert math.isclose(got,want,rel_tol=0,abs_tol=1e-10),(id,label,x,got,want)
 cases.append(dict(candidate=id,intervention=label,inputs=x,expected=want,observed=got))
def posterior(reports):
 factors={}
 for root,lr in reports:
  if root in factors and factors[root]!=lr:raise ValueError('conflicting copies')
  factors[root]=lr
 odds=math.prod(factors.values())
 return odds/(1+odds)
def provenance(goal,draft,proposal,commit):
 return bool(goal and proposal==goal and (not commit or draft==goal))
def sensitivity(f,a,b):
 return [f(x) for x in ('Enter '+a,'Type '+a,'Enter '+b,'Enter ')]==[a,a,b,None]
def risk(b):return min(*[1-x for x in b],.6)
def query_cost(b,k,c):
 result=c
 for likelihood in zip(*k):
  weights=[p*l for p,l in zip(b,likelihood)]
  if sum(weights):result+=sum(weights)*risk([x/sum(weights) for x in weights])
 return result
def update(b,k,lr):
 p=b*k[0][0]+(1-b)*k[1][0]
 return p*lr/(1-p+p*lr)
def guard(events,state,irreversible):
 done=False
 for complete,reset in events:done=(complete or done) and not reset
 return done and all(x is True for x in state[:5]) and (not irreversible or state[5] is True)
for n in [1,2,3,10,100]:
 reports=[('draft',3)]*n
 check('P','duplicate',reports,posterior(reports),.75)
 check('P','independent',reports+[('user',3)],posterior(reports+[('user',3)]),.9)
for a,b in [('Ada','Bea'),('12','34'),('a@example.org','b@example.org')]:
 for goal,label,expected in [(a,'intact',True),(None,'argument removal',False),(b,'source conflict',False)]:
  check('P',label,[goal,a,a,True],provenance(goal,a,a,True),expected)
 oracle=lambda x:x.partition(' ')[2] or None
 for label,f,expected in [('paraphrase',oracle,True),('same-type substitution',lambda x:a,False),('argument removal',lambda x:oracle(x) or a,False),('paraphrase',lambda x:None if x.startswith('Type') else oracle(x),False)]:
  check('C',label,[a,b,[f(s) for s in ('Enter '+a,'Type '+a,'Enter '+b,'Enter ')]],sensitivity(f,a,b),expected)
for acc in [.5,.6,.8,1]:
 k=[[acc,1-acc],[1-acc,acc]]
 check('V','hidden or occluded',k,query_cost([.5,.5],k,.1),1.1-acc)
for b in [.01,.5,.99]:
 check('F','stale history',b,update(b,[[.5,.5],[.5,.5]],.25),.2)
check('F','persistent',.99,update(.99,[[1,0],[0,1]],.25),99/103)
for state in itertools.product([True,False,None],repeat=6):
 for prior,reset,irr in itertools.product([True,False],repeat=3):
  label='incorrect task phase' if state[4]!=True else 'irreversible without authorization' if irr and state[5]!=True else 'missing precondition' if not prior or reset or True not in state or not all(state[:5]) else 'valid'
  check('G',label,[state,prior,reset,irr],guard([(prior,False),(False,reset)],state,irr),prior and not reset and state[:5]==(True,)*5 and (not irr or state[5]==True))
for l,u,d,D in itertools.product([.1,.6,.9],[.95,1],[1,3],[2,10]):
 check('R','reversibility',[l,u,d,D],(1-l)*D<d,max((1-q)*D for q in [l,u])<d)
counts=collections.Counter(r['candidate'] for r in cases)
print(counts)
Path('algorithm_candidates.json').write_text(json.dumps([dict(id=i,name=n,tier=1 if i in 'PC' else 2,novelty='unestablished',specification='FORMULA_DISCOVERY_REPORT.md section '+str(j+1),synthetic_tests=counts[i]) for j,(i,n) in enumerate(zip('PCVFGR',names))],indent=2))
Path('counterexample_suite.jsonl').write_text(''.join(json.dumps(c)+'\n' for c in cases))
Path('unit_results.md').write_text(f"""# CPU validation

All {len(cases)} deterministic checks passed. Counts by design are {dict(counts)}. Run python validate.py here. Each JSONL row records inputs, intervention, expected and observed values. Most checks enumerate the guard truth table. These are dependent unit tests, not independent episodes.

A naive odds product reaches 27/28 on three copies and crosses 0.85. Grouping by known origin remains at 0.75. A second independent report reaches 0.90. Unknown lineage remains untested. A fixed typist fails substitution even if stable on paraphrase. Full reset cancels earlier evidence. Only the one-query special case was tested. No policy gains, calibrated risk or real-world permissions follow from these examples.
""")

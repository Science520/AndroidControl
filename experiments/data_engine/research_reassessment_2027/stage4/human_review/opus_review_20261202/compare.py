import collections,csv,hashlib,json,logging,pathlib,warnings
import numpy as np
from sklearn.metrics import cohen_kappa_score,confusion_matrix
O=pathlib.Path(__file__).resolve().parent
logging.basicConfig(level=logging.INFO,format='%(asctime)s %(message)s')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(n,x):(O/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def main():
 m=json.loads((O/'ai_review_manifest.json').read_text());assert m['status']=='complete' and m['valid_count']==24
 for n,h in m['output_hashes'].items():assert sha(O/n)==h
 r=json.loads((O/'human_export_receipt.json').read_text());assert sha(O/r['file'])==r['sha256']
 logging.info('AI output seal verified; loading frozen human decisions only now')
 human=json.loads((O/r['file']).read_text())['records'];ai={x['review_id']:x for x in map(json.loads,(O/'ai_review_validated.jsonl').read_text().splitlines())};rows=[]
 hlabels=['unique_action_identifiable','multiple_valid_actions','insufficient_information','uncertain'];alabels=['sufficient','partially_sufficient','insufficient','ambiguous','not_assessable']
 matrix=np.zeros((4,5),dtype=int)
 for rec in human:
  a=ai[rec['review_id']];ann=rec['annotation'];result=json.loads(ann['result']) if isinstance(ann['result'],str) else ann['result'];fields={x['from_name']:x['value'] for x in result}
  h=fields['sufficiency']['choices'][0];hc=fields['confidence']['choices'][0];action='\n'.join(fields['independent_action']['text']);evidence='\n'.join(fields['justification']['text']);lab=a['proposed_sufficiency_label']
  assert h in hlabels and lab in alabels;matrix[hlabels.index(h),alabels.index(lab)]+=1
  rows.append({'review_id':rec['review_id'],'task_id':rec['task']['id'],'human_label':h,'ai_label':lab,'human_confidence':hc,'ai_confidence':a['confidence'],'human_supported':h=='unique_action_identifiable','ai_supported':lab=='sufficient','human_action':action,'ai_action':a['preferred_action_description'],'human_evidence':evidence,'ai_evidence':a['explanation'],'human_original':rec,'ai_original':a})
 h=np.array([x['human_supported'] for x in rows],dtype=int);a=np.array([x['ai_supported'] for x in rows],dtype=int)
 agreement=float((h==a).mean());kappa=float(cohen_kappa_score(h,a,labels=[0,1]));rng=np.random.default_rng(20261202);boot=[];undefined=0
 with warnings.catch_warnings():
  warnings.simplefilter('ignore')
  for _ in range(10000):
   idx=rng.integers(0,24,size=24);v=cohen_kappa_score(h[idx],a[idx],labels=[0,1])
   if np.isfinite(v):boot.append(float(v))
   else:undefined+=1
 ci=np.quantile(boot,[.025,.975]).tolist() if boot else None
 direct=[x for x in rows if x['human_label'] in ['unique_action_identifiable','insufficient_information']]
 mapped={'unique_action_identifiable':'sufficient','insufficient_information':'insufficient'}
 direct_agree=sum(mapped[x['human_label']]==x['ai_label'] for x in direct)
 disputed=[x for x in rows if x['human_supported']!=x['ai_supported']]
 both=[x['task_id'] for x in rows if (x['human_label']!='unique_action_identifiable' or x['human_confidence']!='high') and (x['ai_label']!='sufficient' or x['ai_confidence']!='high')]
 stats={'n':24,'binary_exact_agreement_count':int((h==a).sum()),'binary_exact_agreement':agreement,'binary_kappa':kappa,'bootstrap_95_percentile_ci':ci,'bootstrap_draws':10000,'undefined_bootstrap_draws':undefined,'direct_pair_coverage':len(direct),'direct_pair_agreement':direct_agree,'high_confidence_human_disagreements':[x['task_id'] for x in disputed if x['human_confidence']=='high'],'high_confidence_ai_disagreements':[x['task_id'] for x in disputed if x['ai_confidence']=='high'],'both_uncertain_operational_definition':'Each reviewer has either a non-supported native label or confidence below high','both_uncertain_tasks':both,'binary_confusion_labels':[0,1],'binary_confusion':confusion_matrix(h,a,labels=[0,1]).tolist()}
 save('agreement_statistics.json',stats)
 with (O/'human_ai_confusion_matrix.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['human_label']+alabels)
  for label,row in zip(hlabels,matrix):w.writerow([label]+row.tolist())
 with (O/'paired_review_comparison.csv').open('w',newline='') as f:
  keys=[k for k in rows[0] if not k.endswith('_original')];w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows({k:x[k] for k in keys} for x in rows)
 save('paired_reviews.json',rows)
 logging.info('Comparison: %s/24 binary agreement; kappa %.4f; %s label disputes',int((h==a).sum()),kappa,len(disputed))
 print(json.dumps(stats,indent=2))
if __name__=='__main__':main()

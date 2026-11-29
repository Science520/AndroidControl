"""Independent, outcome-blind redundancy measures. No checkpoint predictions read."""
import collections, hashlib, json, logging, pathlib, re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.metrics import accuracy_score, balanced_accuracy_score
HERE=pathlib.Path(__file__).resolve().parents[1]; ROOT=HERE.parents[3]; RR=HERE.parent
logging.basicConfig(level=logging.INFO,format='%(asctime)s %(message)s')
load=lambda p:[json.loads(l) for l in p.read_text().splitlines() if l.strip()]
norm=lambda s:' '.join((s or '').casefold().split())
def lexical(a,b):
    x=set(re.findall(r'\w+',norm(a)));y=set(re.findall(r'\w+',norm(b)))
    return len(x&y)/len(x|y) if x|y else None

def main():
    blocked={tuple(x) for x in json.loads((HERE/'audit/quarantine_train_episodes.json').read_text())}
    summary={}; values=[]
    for ds,base in [('android_control',RR/'lora/data'),('gui_odyssey',ROOT/'experiments/data_engine/second_dataset/gui_odyssey/train/data')]:
        train=[r for r in load(base/'train_subset.jsonl') if (ds,r['episode_id']) not in blocked]
        val=load(base/'eval_validation.jsonl'); logging.info('Fit %s history-only probe: %d train rows',ds,len(train))
        text=lambda r:' '.join(f'lag{len(r["history"])-i}_{a["action"]}' for i,a in enumerate(r['history'])) or 'history_empty'
        X=np.array([text(r) for r in train]); y=np.array([r['target']['action'] for r in train]); groups=[r['episode_id'] for r in train]
        model=lambda:make_pipeline(TfidfVectorizer(ngram_range=(1,2)),LogisticRegression(C=1,max_iter=1000,random_state=20261129))
        oof=np.empty(len(train),dtype=object)
        for fold,(ti,vi) in enumerate(GroupKFold(5).split(X,y,groups)):
            assert not set(np.array(groups)[ti])&set(np.array(groups)[vi])
            fit=model().fit(X[ti],y[ti]);oof[vi]=fit.predict(X[vi]);logging.info('%s fold %d complete',ds,fold+1)
        fit=model().fit(X,y); vp=fit.predict([text(r) for r in val]); lex=[lexical(r['goal'],r['step_instruction']) for r in train]; median=float(np.median([x for x in lex if x is not None]))
        majority=collections.Counter(y).most_common(1)[0][0]
        summary[ds]={'train_rows_after_quarantine':len(train),'train_episodes':len(set(groups)),'lexical_train_median':median,'history_oof_accuracy':accuracy_score(y,oof),'history_oof_balanced_accuracy':balanced_accuracy_score(y,oof),'history_validation_accuracy':accuracy_score([r['target']['action'] for r in val],vp),'majority_validation_accuracy':float(np.mean([r['target']['action']==majority for r in val])),'model':'sklearn TFIDF word 1-2grams + LogisticRegression C1; history action types only; no target arguments in features','semantic_measure':None,'independent_sufficiency':None}
        for split,rs,preds in [('train_oof',train,oof),('validation',val,vp)]:
            for r,p in zip(rs,preds):
                arg=r['target'].get('text',r['target'].get('app_name'));lex=lexical(r['goal'],r['step_instruction'])
                values.append({'dataset_id':ds,'source_id':r['source_id'],'episode_id':r['episode_id'],'split':split,'argument_in_goal':None if not arg else norm(arg) in norm(r['goal']),'argument_in_instruction':None if not arg else norm(arg) in norm(r['step_instruction']),'goal_instruction_jaccard':lex,'lexical_above_train_median':None if lex is None else lex>median,'history_predicted_action_type':str(p),'history_predicts_action_type':bool(p==r['target']['action']),'semantic_overlap':None,'functional_equivalence':None})
    (HERE/'audit/redundancy_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    with (HERE/'data/redundancy_all_matched.jsonl').open('w') as f:
        for r in values:f.write(json.dumps(r)+'\n')
    logging.info('Complete: %d outcome-blind metric rows',len(values))
if __name__=='__main__':main()

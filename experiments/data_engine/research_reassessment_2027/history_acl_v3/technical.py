"""Count, termination and arithmetic audit without replaying a generation."""
from inference import *
from rescore import score
def run():
    rec=[]
    for c in 'ACEOG':
        src=J if c=='A' else V2/'private' if c=='C' else P
        d=J/'A' if c=='A' else V2/'private/C3-1' if c=='C' else proof(c)
        cases=read(src/f'{cohort(c)}.cases')
        gold=read(src/f'{cohort(c)}.gold')
        actual=read(P/f'{c}.checked')
        assert digest(P/f'{c}.metrics')==actual['metrics']
        ids={key(0,a,v['source_id']):(i,a) for i,v in enumerate(cases) for a in (ARMS if c=='A' else C_ARMS)}
        cap=bad=n=0
        for s in policies(c):
            seen=set()
            assert digest(d/f'{s}.jsonl')==actual['raw'][str(s)]
            for x in rows(d/f'{s}.jsonl'):
                assert x['id'] in ids and x['id'] not in seen
                seen.add(x['id']);n+=1
                if x['tokens']==96:
                    cap+=1;i,a=ids[x['id']]
                    bad+=score(x['raw'],gold[cases[i]['source_id']])['I']
            assert seen==set(ids)
        assert cap==actual['cap'] and n==actual['n']
        rec.append(dict(cohort=c,decoded=n,missing=0,duplicates=0,cap=cap,cap_invalid=bad,scorers_equal=True,metrics_sha256=actual['metrics']))
    table('technical.csv',rec)
    assert sum(r['cap'] for r in rec)==sum(r['cap_invalid'] for r in rec)==1
    print('All replay hashes and counts agree')
if __name__=='__main__':run()

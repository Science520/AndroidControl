"""Additional CPU audit on completed phases. Never open predictions of an incomplete cohort."""
from design import *
from stats9 import validated
import numpy as np
def recheck(ph):
    assert os.getenv('CUDA_VISIBLE_DEVICES')==''
    if ph.startswith('B'):assert (N/'transfer.json').exists()
    if ph=='A':assert (N/'gate_A.json').exists()
    if ph=='dev':assert (N/'gate_dev.json').exists()
    from transformers import AutoTokenizer,GenerationConfig
    is3=ph in ('A','B3')
    base=BASE if is3 else BASE9
    tok=AutoTokenizer.from_pretrained(base,local_files_only=True)
    from transformers import AutoConfig
    eos=AutoConfig.from_pretrained(base,local_files_only=True).text_config.eos_token_id
    stops=set(eos if type(eos)==list else [eos])
    q,proof=validated(ph)
    assert proof=={k:v for k,v in get(N/('gate_dev.json' if ph=='dev' else ph+'_scores.json'))['proof'].items() if k in proof}
    b=get(J/f'{ph}.bound')
    meta={(r['id'],r['native']):r for r in b}
    obs=collections.defaultdict(list)
    for (i,s,native),x in q.items():
        suff=x['suffix']
        assert 1<=len(suff)<=96 and (len(suff)==96 or suff[-1] in stops) and stops.isdisjoint(suff[:-1])
        assert x['raw']==tok.decode(suff if is3 or suff[-1] not in stops else suff[:-1],skip_special_tokens=is3)
        assert x['binding']==sha(dump(meta[i,native]))
        obs[x['seed']].append(x)
    metrics={}
    for s,xs in obs.items():
        metrics[str(s)]=dict(rows=len(xs),batch_sizes=sorted(set(v['batch'] for v in xs)),
            generation_batch_median_p95_s=np.quantile([v['seconds'] for v in xs],[.5,.95]).tolist(),
            total_batch_median_p95_s=np.quantile([v['e2e'] for v in xs],[.5,.95]).tolist(),
            output_tokens_median_p95=np.quantile([v['tokens'] for v in xs],[.5,.95]).tolist(),
            hit_limit=sum(v['tokens']==96 for v in xs),
            allocated_mib=max(v['peak'] for v in xs)/2**20,reserved_mib=max(v['reserved'] for v in xs)/2**20)
    save(N/f'{ph}_timing.json',metrics)
    log('validated all suffixes',ph,len(q),metrics)
if __name__=='__main__':
    for ph in sys.argv[1:]:recheck(ph)

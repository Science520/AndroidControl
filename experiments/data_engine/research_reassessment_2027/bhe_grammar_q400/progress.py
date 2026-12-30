from core import *
from collections import Counter
def status():
    state=read(D/'manifest.json')
    stage=state['stage']
    if stage=='sealed':
        log('sealed all stages',read(O/'production.json')['count'])
        return
    counts=Counter()
    for s in stage_seeds(stage):
        for a in orders(s):
            count=sum(1 for f in (D/stage/str(s)/a).glob('*.json'))
            if count:counts[str(s)+a]=count*8
    log(stage,sum(counts.values()),'of',{'smoke':256,'pilot':1600,'production':64000}[stage],dict(counts))
    for attempt in state['attempts']:
        p=D/'attempts'/attempt
        if (p/'receipt.json').exists():
            r=read(p/'receipt.json');log(attempt,'exit',r['exit_code'],'returned',r['same_identity'])
        elif (p/'worker.log').exists():
            lines=[s for s in (p/'worker.log').read_text().splitlines() if s.startswith('20')]
            if lines:log(attempt,lines[-1])
if __name__=='__main__':status()

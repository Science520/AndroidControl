"""Observe only the manager and live device telemetry. Exit early on stalls or handoff."""
import time,sys,json
from progress import check,j,tailrow
def wait(phase,duration):
    start=prev=time.monotonic()
    seen=None; last_change=prev; zeros=[0]*4; errors=0
    while True:
        now=time.monotonic()
        try:
            k,m=check(phase)
            w=tailrow(j/'witness.jsonl')
        except Exception as e:
            errors+=1
            if errors>=2:raise
            print('Investigating',repr(e),flush=True)
            time.sleep(2)
            continue
        errors=0
        if k!='run':
            print(phase,k,*m,flush=True)
            return
        if seen!=m[1]:
            seen=m[1]
            last_change=now
        if now-last_change>240:
            raise RuntimeError('no new job progress marks for four minutes')
        for x in w['cards']:
            i=x['i']
            zeros[i]=zeros[i]+1 if x['u']==0 else 0
            if zeros[i]>=3:raise RuntimeError('check utilization on '+str(i))
        if now==start or now-prev>=300 or now-start>=duration or prev==start or m[-2]>9:
            print(phase,*m,flush=True)
            prev=now
        if m[-2]>9 or now-start>=duration:return
        time.sleep(min(10,duration-(now-start)))
if __name__=='__main__':wait(sys.argv[1],float(sys.argv[2]))

"""Retryable byte ranges on the pinned HF origin. No credentials or signed URLs logged."""
from official import *
import threading,random,concurrent.futures
block=4*2**20
parts=J/'ranges'
meta=get(J/'upstream.json')
assert meta['sha']==REV9 and meta['id']==repo
weights={e['rfilename']:e for e in meta['siblings'] if e['rfilename'].endswith('.safetensors')}
assert len(weights)==4
def chunk(label,n,mode):
    p=parts/label/str(n);size=weights[label]['size'];start=n*block;end=min(size,start+block)
    if p.is_file() and p.stat().st_size==end-start:return 'cached'
    f=BASE9/(label+'.part')
    if f.exists() and f.stat().st_size>=end:return 'prefix'
    tick=time.monotonic()
    for a in range(5):
        try:
            with requests.Session() as c:
                c.trust_env=(mode=='configured')
                with c.get(f'https://huggingface.co/{repo}/resolve/{REV9}/{label}',headers={'Range':f'bytes={start}-{end-1}','Accept-Encoding':'identity'},stream=True,timeout=(15,45)) as r:
                    if r.status_code in (429,503):
                        time.sleep(max(15,int(r.headers.get('retry-after','15'))));continue
                    if r.status_code!=206 or r.headers.get('content-range')!=f'bytes {start}-{end-1}/{size}':
                        raise ValueError('bad range')
                    data=r.content
                    assert len(data)==end-start
                    with p.open('xb') as handle:handle.write(data)
                    return (mode,n,len(data),round(time.monotonic()-tick,2))
        except (requests.RequestException,ValueError) as e:
            log('retry',mode,n,type(e).__name__)
            time.sleep(a+1)
    raise RuntimeError((label,n))
def main():
    authorized()
    parts.mkdir(exist_ok=True)
    tasks=[]
    for k,label in enumerate(sorted(weights)):
        (parts/label).mkdir(exist_ok=True)
        if (BASE9/label).exists():continue
        if sys.argv[1]=='test':
            tasks.extend((label,i,mode) for i,mode in [(50,'configured'),(51,'direct')])
        else:
            tasks.extend((label,i,sys.argv[1]) for i in reversed(range(math.ceil(weights[label]['size']/block))))
    log('ranges',len(tasks))
    with ThreadPoolExecutor(max_workers=int(sys.argv[2])) as ex:
        for i,f in enumerate(concurrent.futures.as_completed([ex.submit(chunk,*v) for v in tasks])):
            result=f.result()
            if i<16 or i%20==0:log('received',i+1,result)
    log('range queue complete')
if __name__=='__main__':main()

"""Durably resume only the official model weight files from independently verified byte ranges."""
from pieces import *
from concurrent.futures import as_completed
from random import Random
from threading import local
import fcntl
net=local()
def fetch(name,n):
    root=parts/name
    p=root/str(n)
    total=weights[name]['size']
    lo=n*block; hi=min(total,lo+block)
    if p.exists() and p.stat().st_size==hi-lo:return 'cached'
    tmp=root/('partial-'+str(n))
    prefix=BASE9/(name+'.part')
    if not tmp.exists() and prefix.exists() and prefix.stat().st_size>lo:
        with prefix.open('rb') as fp:
            fp.seek(lo)
            tmp.write_bytes(fp.read(hi-lo))
    if not hasattr(net,'s'):
        net.s=requests.Session()
        net.s.trust_env=True
    for attempt in range(12):
        if (BASE9/name).exists():return 'snapshot'
        a=lo+(tmp.stat().st_size if tmp.exists() else 0)
        if a==hi:
            tmp.rename(p);return 'done'
        assert a<hi
        try:
            with net.s.get(f'https://huggingface.co/{repo}/resolve/{REV9}/{name}',headers={'Range':f'bytes={a}-{hi-1}','Accept-Encoding':'identity'},stream=True,timeout=(45,90)) as res:
                if res.status_code in (429,503):
                    log('server delay',res.status_code,n)
                    time.sleep(max(30,int(res.headers.get('Retry-After','60'))));continue
                if res.status_code!=206 or res.headers.get('content-range')!=f'bytes {a}-{hi-1}/{total}':
                    log('bad range',res.status_code,n)
                    time.sleep(10);continue
                with tmp.open('ab') as f:
                    for buf in res.iter_content(65536):
                        f.write(buf)
                if tmp.stat().st_size==hi-lo:
                    tmp.rename(p)
                    return 'done'
        except requests.RequestException as e:
            log('retry',name,n,attempt,type(e).__name__)
            time.sleep(min(30,2**attempt))
    return 'retry later'
def run(labels,workers):
    authorized()
    parts.mkdir(exist_ok=True)
    tasks=[]
    locks=[]
    for i in labels:
        name=sorted(weights)[int(i)-1]
        if (BASE9/name).exists():continue
        root=parts/name
        root.mkdir(exist_ok=True)
        locks.append((root/'owner').open('a'))
        fcntl.flock(locks[-1],fcntl.LOCK_EX|fcntl.LOCK_NB)
        for n in range(math.ceil(weights[name]['size']/block)):
            tasks.append((name,n))
    Random(16).shuffle(tasks)
    log('start',labels,len(tasks),'blocks, concurrency',workers)
    with ThreadPoolExecutor(max_workers=workers) as ex:
        counts=collections.Counter()
        for i,f in enumerate(as_completed([ex.submit(fetch,*v) for v in tasks])):
            counts[f.result()]+=1
            if i<5 or i%10==0:log('received',i+1,counts)
    for lock in locks:
        root=Path(lock.name).parent
        name=root.name
        if (BASE9/name).exists():continue
        dest=BASE9/(name+'.assembled')
        with dest.open('wb') as out:
            for k in range(math.ceil(weights[name]['size']/block)):
                out.write((root/str(k)).read_bytes())
        assert dest.stat().st_size==weights[name]['size'] and digest(dest)==weights[name]['lfs']['sha256']
        dest.rename(BASE9/name)
        log('verified official digest',name)
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]))

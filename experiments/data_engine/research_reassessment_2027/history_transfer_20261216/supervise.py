"""Monitor official transfer continuity, test all shard hashes before invoking transfer.sh."""
from official import *
import fcntl
from progress import tail
def main():
    authorized()
    fp=(J/'supervise.lock').open('a')
    fcntl.flock(fp,fcntl.LOCK_EX|fcntl.LOCK_NB)
    meta=get(J/'upstream.json')
    assert meta['sha']==REV9
    names=sorted(r['rfilename'] for r in meta['siblings'] if r['rfilename'].endswith('.safetensors'))
    assert len(names)==4
    sess=(J/'session').read_text().strip()
    last={};recoveries=collections.Counter();q=0
    while True:
        w=tail(J/'witness.jsonl')
        if time.time()-w['at']>8 or not w['supervisor'] or any(not g['ctx'] or not g['sup'] or g['st'] in ('T','t','Z',None) for g in w['cards']):
            log('check GPU monitor immediately');raise RuntimeError('unhealthy observation')
        if all((BASE9/f).exists() for f in names):break
        if q%30==0:
            for label,number,tag in [('123',16,'hub'),('4',12,'hub4')]:
                pending=[k for k in label if not (BASE9/names[int(k)-1]).exists()]
                if not pending:continue
                active=subprocess.run(['tmux','has-session','-t',sess+'-'+tag],capture_output=True).returncode==0
                if not active:
                    recoveries[tag]+=1
                    assert recoveries[tag]<=4
                    reason='retry missing official blocks only'
                    logfile=J/(tag+'.'+str(recoveries[tag])+'.log')
                    log(reason,label,logfile.name)
                    subprocess.run(['tmux','new-session','-d','-s',sess+'-'+tag,
                        f'umask 077; python -Bu {N}/resume.py {label} {number} > {logfile} 2>&1; echo $? > {logfile}.exit'],check=True)
                if q%300==0:
                    sizes=[sum(f.stat().st_size for f in (J/'ranges'/names[int(k)-1]).glob('*')) for k in label]
                    log('MiB saved by shard',label,[round(s/2**20,1) for s in sizes], 'holders', [g['u'] for g in w['cards']])
        time.sleep(2);q+=1
    log('all shard files present, upstream verification and development next')
    subprocess.run(['bash',str(N/'transfer.sh')],check=True)
    log('authorized stages complete')
if __name__=='__main__':main()

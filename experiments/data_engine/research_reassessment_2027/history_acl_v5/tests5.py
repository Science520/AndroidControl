from cycle import *
from patchstats import locate,summarize
def model(s,c):
    for f in Q.glob('sfit*-1/launch.json'):
        for job,t in read(f)['tasks'].items():
            if (t['seed'],t['c'])==(s,c):
                return str((f.parent/job/'3999').relative_to(ROOT))
    raise ValueError(s,c)
def diag(i,s,inp,r):
    z=plan(i,s,'fixed',0,None,'s',model(s,'fixed'),worker='probe.py')
    z.update(inference=str(Q/inp),r=r)
    return z
def runprobe():
    assert (Q/'s.completed').is_file()
    f=seal('PROBE_LOCK',[W/a for a in ['PROBE.md','events.json','events.py','probeset.py','probe.py','patchstats.py','EVAL_LOCK_s.json']]+[Q/v for v in ['patchdev','patchN','local']])
    d=run('locate',[diag(0,5101,'patchdev',40*29*4)],1600,[f,W/'events.json'])
    locate(next(d.glob('acl5_*')))
    f2=seal('VALIDATION_LOCK',[f,W/'site.json',W/'localize.csv'])
    ds=[]
    for key in ['local','patchN']:
        count=4*4608 if key=='local' else 4*7*384+192
        d=run(key,[diag(i,5101+i,key,count) for i in range(2)],3500,[f2,W/'events.json',W/'site.json'])
        ds.extend(sorted(d.glob('acl5_*')))
    summarize(ds)
if __name__=='__main__':runprobe()

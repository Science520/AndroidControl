import json,os,subprocess
from episodes import ask,P
child=dict(os.environ,CUDA_VISIBLE_DEVICES='')
child.pop('LD_LIBRARY_PATH',None)
with subprocess.Popen(['bash','model.sh','5102'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,env=child) as proc:
    q=json.loads((P/'smoke.in').read_text().splitlines()[0])
    q.update(history=[dict(action='open_app',app_name='contacts')])
    for arm,cell in [('fixed','Hkab'),('all_four','Tkab')]:
        result=ask(proc,dict(q,arm=arm,cell=cell))
        print(arm,cell,result['error'],result['raw'],flush=True)
    proc.stdin.close()
    assert proc.wait(45)==0

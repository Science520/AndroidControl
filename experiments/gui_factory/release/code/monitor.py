import json,subprocess,time
from common import *
p=BASE/'logs/gpu_utilization.jsonl'
while True:
 try:
  r=subprocess.run(['nvidia-smi','--query-gpu=index,uuid,memory.used,utilization.gpu,power.draw','--format=csv,noheader,nounits'],text=True,capture_output=True,timeout=15)
  if p.exists() and p.stat().st_size>10*1024**2:p.rename(p.with_name('gpu_utilization.'+str(time.time_ns())+'.jsonl'))
  with p.open('a') as f:f.write(json.dumps({'at':now(),'stdout':r.stdout,'exit_code':r.returncode})+'\n')
 except Exception as e:log(str(e))
 time.sleep(30)

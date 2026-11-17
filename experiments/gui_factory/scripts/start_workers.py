import shlex,subprocess,sys
from common import *
python=ROOT/'experiments/remote_a100/runtime/review-env/bin/python'
for cls,session in [('factory','gui_factory'),('embeddings','gui_embeddings'),('teacher','gui_teacher'),('relations','gui_relations'),('training','gui_training'),('evaluation','gui_evaluation')]:
 command=shlex.join([str(python),'-u',str(BASE/'scripts/jobs.py'),'worker',cls])+' >> '+shlex.quote(str(BASE/'logs'/f'worker_{cls}.log'))+' 2>&1'
 exists=subprocess.run(['tmux','has-session','-t',session],capture_output=True).returncode==0
 if exists:
  names=subprocess.check_output(['tmux','list-windows','-t',session,'-F','#{window_name}'],text=True).splitlines()
  if 'queue' in names:continue
  subprocess.run(['tmux','new-window','-d','-t',session,'-n','queue',command],check=True)
 else:subprocess.run(['tmux','new-session','-d','-s',session,'-n','queue',command],check=True)
command=shlex.join([str(python),'-u',str(BASE/'scripts/monitor.py')])+' >> '+shlex.quote(str(BASE/'logs/monitor.log'))+' 2>&1'
names=subprocess.check_output(['tmux','list-windows','-t','gui_factory','-F','#{window_name}'],text=True).splitlines()
if 'monitor' not in names:subprocess.run(['tmux','new-window','-d','-t','gui_factory','-n','monitor',command],check=True)
log('Six persistent logical workers and GPU history monitor are ready; no idle GPU computation')

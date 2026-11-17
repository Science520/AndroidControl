import os,pathlib,tempfile,unittest,json,subprocess,sys,time
from unittest.mock import patch
import lease
class LeaseTests(unittest.TestCase):
 def test_pid_start_identity(self):
  i=lease.identity(os.getpid());self.assertTrue(lease.alive(i));i['start_ticks']+=1;self.assertFalse(lease.alive(i))
 def test_idle_and_busy(self):
  s={'gpus':[{'uuid':'x','memory_mib':0,'utilization':0}],'gpu_processes':[]};self.assertTrue(lease.eligible(s,'x'));self.assertFalse(lease.eligible(s,'missing'));s['gpu_processes']=[{'gpu_uuid':'x'}];self.assertFalse(lease.eligible(s,'x'))
 def test_memory_and_utilization_guard(self):
  for mem,util in [(65,0),(0,1)]:self.assertFalse(lease.eligible({'gpus':[{'uuid':'x','memory_mib':mem,'utilization':util}],'gpu_processes':[]},'x'))
 def test_immutable_write(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'x';lease.write(p,{},True)
   with self.assertRaises(FileExistsError):lease.write(p,{},True)
 def test_original_busy_restore_refused(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)
   with patch.object(lease,'verified_manifest',return_value=(p,{'owner':None,'original_workloads':[{'pid':1}]})):
    with self.assertRaisesRegex(RuntimeError,'no approved restoration adapter'):lease.restore(p)
 def test_restore_live_owner_refused(self):
  with patch.object(lease,'verified_manifest',return_value=(pathlib.Path('/tmp'),{'owner':lease.identity(os.getpid())})):
   with self.assertRaisesRegex(RuntimeError,'owner still alive'):lease.restore('/tmp')
 def test_release_is_idempotent_without_rechecking_foreign_gpu(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d);(p/'released.json').write_text('{}');(p/'restoration_report.json').write_text('{"verified":true}')
   with patch.object(lease,'verified_manifest',return_value=(p,{})),patch.object(lease,'gpu_state',side_effect=AssertionError('must not touch later allocation')):
    self.assertTrue(lease.restore(p)['verified'])
if __name__=='__main__':unittest.main()

import json,pathlib,tempfile,unittest
from unittest.mock import patch
import holders,lease
class RestorationTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.d=pathlib.Path(self.tmp.name)
  self.m={'owner':{'pid':99},'original_workloads':[],'affected_gpu_uuids':['GPU-x']}
 def tearDown(self):self.tmp.cleanup()
 def test_live_owner_refused(self):
  with patch.object(lease,'verified_manifest',return_value=(self.d,self.m)),patch.object(lease,'alive',return_value=True):
   with self.assertRaisesRegex(RuntimeError,'owner'):lease._restore(self.d)
 def test_foreign_cuda_never_signalled(self):
  with patch.object(lease,'verified_manifest',return_value=(self.d,self.m)),patch.object(lease,'alive',return_value=False),patch.object(lease,'gpu_state',return_value={}),patch.object(lease,'eligible',return_value=False),patch.object(lease.time,'sleep'),patch.object(lease.os,'kill') as kill:
   with self.assertRaisesRegex(RuntimeError,'CUDA'):lease._restore(self.d)
   kill.assert_not_called();self.assertFalse((self.d/'restoration_report.json').exists())
 def test_restore_failure_cannot_mark_complete(self):
  with patch.object(lease,'verified_manifest',return_value=(self.d,self.m)),patch.object(lease,'alive',return_value=False),patch.object(lease,'gpu_state',return_value={}),patch.object(lease,'eligible',return_value=True),patch.object(lease.time,'sleep'),patch.object(holders,'restore_suspended',side_effect=RuntimeError('failure')):
   with self.assertRaises(RuntimeError):lease._restore(self.d)
   self.assertTrue((self.d/'gpu_lease_released.json').exists());self.assertFalse((self.d/'restoration_report.json').exists())
 def test_separate_states_success_and_idempotence(self):
  with patch.object(lease,'verified_manifest',return_value=(self.d,self.m)),patch.object(lease,'alive',return_value=False),patch.object(lease,'gpu_state',return_value={}),patch.object(lease,'eligible',return_value=True),patch.object(lease.time,'sleep'),patch.object(holders,'restore_suspended',return_value=[]) as restore:
   r=lease._restore(self.d);self.assertTrue(r['gpu_lease_released']);self.assertTrue(r['original_holders_restored']);self.assertEqual(r['genuine_training_jobs_restored'],'not_applicable_none_suspended');lease._restore(self.d);restore.assert_called_once()
 def test_no_intent_means_no_holder_restart(self):
  with patch.object(holders,'restore') as restore:
   self.assertEqual(holders.restore_suspended(self.d,{'original_workloads':[{}]}),[]);restore.assert_not_called()
 def test_profile_tampering_refused(self):
  (self.d/'holder-suspension-intent.json').write_text('{}');(self.d/'profile.json').write_text('{}')
  with patch.object(holders,'restore') as restore:
   with self.assertRaisesRegex(RuntimeError,'hash'):holders.restore_suspended(self.d,{'original_workloads':[{'profile':'profile.json','sha256':'invalid'}]})
   restore.assert_not_called()
 def test_pid_reuse_not_alive(self):
  with patch.object(lease,'identity',return_value={'pid':12,'start_ticks':9,'boot_id':'a'}):self.assertFalse(lease.alive({'pid':12,'start_ticks':8,'boot_id':'a'}))
 def test_release_requires_two_idle_samples(self):
  with patch.object(lease,'verified_manifest',return_value=(self.d,self.m)),patch.object(lease,'alive',return_value=False),patch.object(lease,'gpu_state',return_value={}),patch.object(lease,'eligible',side_effect=[True,False,True,True]) as eligible,patch.object(lease.time,'sleep'),patch.object(holders,'restore_suspended',return_value=[]):
   lease._restore(self.d);self.assertEqual(eligible.call_count,4)
 def test_watchdog_retries_failure(self):
  import contextlib
  (self.d/'queue').mkdir()
  with patch.object(lease,'verified_manifest',return_value=(self.d,self.m)),patch.object(lease,'FACTORY',self.d),patch.object(lease,'alive',return_value=False),patch.object(lease.time,'sleep'),patch.object(lease,'restore',side_effect=[RuntimeError('temporary'),{}]) as restore:
   lease.watchdog(self.d);self.assertEqual(restore.call_count,2);self.assertEqual(len(list(self.d.glob('recovery-failure-*.json'))),1)
if __name__=='__main__':unittest.main()

import unittest
from selection_feasibility import solve
class SolverTests(unittest.TestCase):
 def setUp(self):self.r=[dict(image='a',step=1,tokens=10,instruction_hash='i'),dict(image='b',step=1,tokens=12,instruction_hash='j')]
 def test_reference_and_distinct_impossible(self):
  c=[dict(r,slot=i) for i,r in enumerate(self.r)];self.assertTrue(solve(self.r,c)['feasible']);self.assertEqual(solve(self.r,c,True)['status'],2)
 def test_real_alternative_same_budget(self):
  c=[dict(r,slot=i) for i,r in enumerate(self.r)]+[dict(self.r[0],slot=0,instruction_hash='k')];self.assertTrue(solve(self.r,c,True)['feasible'])
 def test_tokens_never_relaxed(self):
  c=[dict(r,slot=i) for i,r in enumerate(self.r)]+[dict(self.r[0],slot=0,instruction_hash='k',tokens=11)];self.assertFalse(solve(self.r,c,True)['feasible'])
 def test_step_image_mismatch_rejected(self):
  with self.assertRaises(AssertionError):solve(self.r,[dict(self.r[0],slot=0,image='b')])
if __name__=='__main__':unittest.main()

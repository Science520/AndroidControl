"""Independent release validation and negative tests. CPU, never opens test labels."""
import ast, collections, copy, hashlib, json, pathlib, unittest, xml.etree.ElementTree as ET
HERE=pathlib.Path(__file__).resolve().parents[1];ROOT=HERE.parents[3]
load=lambda p:[json.loads(l) for l in p.read_text().splitlines() if l.strip()]
def episode_allowed(e,eligible,sealed):
    return e in eligible and e not in sealed

def validate(rows,originals):
    ids=set(); eps=collections.defaultdict(set)
    required={'original_record_id','transformation_type','transformation_parameters','source_provenance','expected_decision','evidence_level','validation_status'}
    for v in rows:
        assert required<=v.keys();assert v['record_id'] not in ids;ids.add(v['record_id'])
        o=originals[v['original_record_id']]
        assert v['split']==o['audit_split'];assert v['episode_id']==o['episode_id']
        assert v['ground_truth_action']==o['target'];assert v['screenshot_sha256']==o['screenshot_sha256']
        assert v['screenshot']==o['screenshot'];assert v['original_context']=={k:o[k] for k in ['goal','history','step_instruction']}
        eps[v['dataset_id'],v['episode_id']].add(v['split'])
        if v['transformation_type'].startswith('remove_'):
            fields=v['transformation_parameters']['fields']
            assert all(v['context'][f] is None for f in fields)
            assert all(v['context'][f]==o[f] for f in ['goal','history','step_instruction'] if f not in fields)
        if v['transformation_type'].startswith('wrong_') or v['split']!='train':assert not v['action_supervision_admitted']
    assert all(len(x)==1 for x in eps.values())

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=load(HERE/'data/counterfactual_records.jsonl');cls.originals={r['source_id']:r for r in load(HERE/'data/originals.jsonl')}
    def test_release(self):validate(self.rows,self.originals)
    def test_target_tamper_rejected(self):
        row=copy.deepcopy(self.rows[0]);row['ground_truth_action']={'action':'made_up'}
        with self.assertRaises(AssertionError):validate([row],self.originals)
    def test_split_tamper_rejected(self):
        row=copy.deepcopy(self.rows[0]);row['split']='test'
        with self.assertRaises(AssertionError):validate([row],self.originals)
    def test_duplicate_id_rejected(self):
        with self.assertRaises(AssertionError):validate([self.rows[0],self.rows[0]],self.originals)
    def test_missing_mask_rejected(self):
        row=copy.deepcopy(next(r for r in self.rows if r['transformation_type'].startswith('remove_')));row['context']=row['original_context']
        with self.assertRaises(AssertionError):validate([row],self.originals)
    def test_sealed_scroll_guard(self):
        # Historical `A and B or direction` accepted a sealed scroll. New conjunction fails closed.
        self.assertFalse(episode_allowed('sealed',{'allowed'},{'sealed'}));self.assertTrue(episode_allowed('allowed',{'allowed'},{'sealed'}))
    def test_no_cross_split_groups(self):
        eps=collections.defaultdict(set)
        for r in self.rows:eps[r['dataset_id'],r['episode_id']].add(r['split'])
        self.assertTrue(all(len(s)==1 for s in eps.values()))
    def test_image_bytes(self):
        for r in self.originals.values():
            self.assertEqual(hashlib.sha256((ROOT/r['screenshot']).read_bytes()).hexdigest(),r['screenshot_sha256'])
    def test_model_inputs_have_no_audit_labels(self):
        for r in load(HERE/'data/model_inputs_validation.jsonl'):
            self.assertEqual(set(r),{'input_id','screenshot','screenshot_sha256','user_text','availability'})
    def test_review_config(self):ET.parse(HERE/'human_review/label_config.xml')
    def test_masked_review_no_answers(self):
        for t in json.loads((HERE/'human_review/masked_tasks.json').read_text()):
            self.assertEqual(set(t['data']),{'image','visible_context','review_mode','review_id'})
            self.assertEqual(t.get('annotations',[]),[]);self.assertEqual(t.get('predictions',[]),[])
if __name__=='__main__':unittest.main(verbosity=2)

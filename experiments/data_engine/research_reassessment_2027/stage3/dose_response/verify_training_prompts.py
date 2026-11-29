"""CPU check of the prompts a stage-3 training run actually used. The wrapper logs every prompt handed to train_masked;
train_masked logs every training exposure (exposures.jsonl, in order). This script (1) rebuilds each logged prompt from the
data files and compares hashes, (2) matches the exposures, in order, to logged prompts, (3) re-derives the exposure order
from the seed, (4) for mix runs counts how many exposures showed the instruction. usage: verify_training_prompts.py RUN_DIR"""
import collections, hashlib, json, pathlib, random, sys
import ctx_common as C
run = pathlib.Path(sys.argv[1]); wrap = json.loads((run / 'wrapper.json').read_text()); conf = json.loads((run / 'config.json').read_text()); res = json.loads((run / 'result.json').read_text()); ctx = wrap['true_condition']; mode = wrap['mode']
h = lambda s: hashlib.sha256(s.encode()).hexdigest(); build = C.train_text(mode); load = lambda f: [json.loads(l) for l in (C.HERE / 'data' / f).read_text().splitlines()]
train = load(f'train_{ctx}.jsonl'); rows = {}
for f in (f'train_{ctx}.jsonl', 'eval_validation.jsonl', 'eval_probe_labelled.jsonl'):
    for r in load(f): rows.setdefault(r['source_id'], []).append(r)
log = [json.loads(l) for l in (run.parent / (run.name + '.prompts.jsonl')).read_text().splitlines()]; ex = [json.loads(l) for l in (run / 'exposures.jsonl').read_text().splitlines()]
bad = sum(1 for e in log if e['user_text_sha256'] not in {h(build(r, 'step')) for r in rows[e['source_id']]})            # (1)
want = {r['source_id']: h(build(r, 'step')) for r in train}; flag = {r['source_id']: r.get('ctx_step', True) for r in train}; p = 0; matched = 0; shown = collections.Counter()
for e in ex:                                                                                                                 # (2)
    while p < len(log) and not (log[p]['source_id'] == e['source_id'] and log[p]['user_text_sha256'] == want[e['source_id']]): p += 1
    if p < len(log): matched += 1; shown[bool(flag[e['source_id']])] += 1; p += 1
smoke = res['mode'] == 'smoke'; tr = train[:16] if smoke else train; rng = random.Random(conf['seed']); sched = []                # (3) same construction as train_masked.main
while len(sched) < len(ex):
    idx = list(range(len(tr))); rng.shuffle(idx); sched.extend(idx)
order_ok = [tr[i]['source_id'] for i in sched[:len(ex)]] == [e['source_id'] for e in ex]
out = {'run': run.name, 'true_condition': ctx, 'seed': conf['seed'], 'logged_prompts': len(log), 'logged_prompts_not_matching_a_rebuilt_prompt': bad, 'training_exposures': len(ex), 'exposures_matched_in_order_to_a_logged_training_prompt': matched,
       'exposure_order_equals_seeded_schedule': order_ok, 'exposures_with_instruction_shown': shown[True], 'exposures_without_instruction': shown[False], 'optimizer_steps': res['optimizer_steps'], 'image_exposures': res['image_exposures'],
       'example_prompts': {'with_instruction' if flag[r['source_id']] else 'without_instruction': build(r, 'step') for r in tr[:40]}}
out['ok'] = bad == 0 and matched == len(ex) and order_ok and res['completed']; (run / 'prompt_verification.json').write_text(json.dumps(out, indent=1, ensure_ascii=False)); print(json.dumps({k: v for k, v in out.items() if k != 'example_prompts'}))

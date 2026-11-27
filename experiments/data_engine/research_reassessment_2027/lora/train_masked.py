"""Masked-input LoRA runs on AndroidControl. Derived from the validated B1 script
(experiments/gui_factory/learning-20261117-b1-full/scripts/train_bc.py, left untouched): same base model and pinned
revision, same LoRA (r=8, alpha=16, q_proj+v_proj), AdamW 2e-4 / wd 0.01, batch 1 x accumulation 4, grad clip 1.0,
linear schedule, assistant-only loss, exposure/token logging, hash-manifested checkpoints.

What differs from B1, and why
  * data: AndroidControl rows built by build_data.py (B1 used AITW rows), so the action schema is AndroidControl's
  * --condition decides which information enters the prompt; NOTHING else differs between conditions:
        screen        screenshot only
        goal_history  screenshot + episode goal + the previous <=3 actions as text (no extra screenshots, so every
                      condition has exactly one image per example)
        step          screenshot + exact step instruction
  * max_pixels 448*28*28 (B1: 256*28*28): the same cap the frozen embeddings of the sufficiency profile were made with
  * no checkpoint selection: the final checkpoint is evaluated, so no condition is picked by validation loss
  * evaluation by generation on the official validation pool and on 600 probe-labelled held-out train steps
The sealed test split is never read.
"""
import argparse, collections, hashlib, json, math, os, pathlib, random, time
import numpy as np
import torch
from PIL import Image
from transformers import AutoProcessor, Qwen2_5_VLForConditionalGeneration, get_linear_schedule_with_warmup
from peft import LoraConfig, get_peft_model

HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parents[3]
MODEL = ROOT / 'experiments/remote_a100/runtime/models/qwen25_vl_3b/66285546d2b821cf421d4f5eb2576359d3770cd3'
SYSTEM = ('You control an Android device. Given one screenshot and the information below, return only one JSON action. Supported schemas: '
          '{"action":"click","x":x,"y":y} and {"action":"long_press","x":x,"y":y} with coordinates normalized from 0 to 1; '
          '{"action":"scroll","direction":"up"} with direction up, down, left or right; {"action":"type","text":"..."}; {"action":"open_app","app_name":"..."}; '
          '{"action":"back"}; {"action":"home"}; {"action":"wait"}. Do not include explanations.')
TYPES = ['click', 'long_press', 'scroll', 'type', 'open_app', 'back', 'home', 'wait']
RADIUS = 0.14  # same tolerance as the frozen-feature probes
dumps = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))


def sha(p): return hashlib.file_digest(pathlib.Path(p).open('rb'), 'sha256').hexdigest()
def save(p, x):
    tmp = p.with_suffix(p.suffix + '.tmp'); tmp.write_text(json.dumps(x, indent=2) + '\n'); os.replace(tmp, p)
def log(s): print(time.strftime('%FT%TZ', time.gmtime()), s, flush=True)


def user_text(r, condition):
    if condition == 'screen': return 'Choose the next action.'
    if condition == 'step': return f"Instruction: {r['step_instruction']}\nChoose the next action."
    if condition == 'goal': return f"Goal: {r['goal']}\nChoose the next action."  # added after seed 1: diagnostic, separates goal from history
    h = '\n'.join(f'{i + 1}. {dumps(a)}' for i, a in enumerate(r['history'])) or 'none'
    return f"Goal: {r['goal']}\nPrevious actions:\n{h}\nChoose the next action."


def valid(x):
    if not isinstance(x, dict): return False
    t = x.get('action'); num = lambda v: type(v) in (int, float) and math.isfinite(v) and 0 <= v <= 1
    if t in ('click', 'long_press'): return set(x) == {'action', 'x', 'y'} and num(x['x']) and num(x['y'])
    if t == 'scroll': return set(x) == {'action', 'direction'} and x['direction'] in ('up', 'down', 'left', 'right')
    if t == 'type': return set(x) == {'action', 'text'} and isinstance(x['text'], str)
    if t == 'open_app': return set(x) == {'action', 'app_name'} and isinstance(x['app_name'], str)
    return t in ('back', 'home', 'wait') and set(x) == {'action'}


def strict(raw):
    def pairs(ps):
        d = {}
        for k, v in ps:
            if k in d: raise ValueError('duplicate key')
            d[k] = v
        return d
    x = json.loads(raw, object_pairs_hook=pairs, parse_constant=lambda s: (_ for _ in ()).throw(ValueError(s)))
    if not valid(x): raise ValueError('invalid action schema')
    return x


def score(pred, truth):
    """(type_correct, step_correct, coordinate_error or None)"""
    if pred['action'] != truth['action']: return False, False, None
    t = truth['action']
    if t in ('click', 'long_press'):
        d = math.dist([pred['x'], pred['y']], [truth['x'], truth['y']]); return True, d <= RADIUS, d
    if t == 'scroll': return True, pred['direction'] == truth['direction'], None
    if t == 'type': return True, pred['text'].strip().casefold() == truth['text'].strip().casefold(), None
    if t == 'open_app': return True, pred['app_name'].strip().casefold() == truth['app_name'].strip().casefold(), None
    return True, True, None


def summarise(results):
    n = len(results); eps = collections.defaultdict(list)
    for r in results: eps[r['episode_id']].append(r)
    per = {}
    for t in TYPES:
        tp = sum(r['truth_type'] == t and r.get('pred_type') == t for r in results); fn = sum(r['truth_type'] == t and r.get('pred_type') != t for r in results); fp = sum(r['truth_type'] != t and r.get('pred_type') == t for r in results)
        sup = tp + fn
        if sup or fp:
            per[t] = {'support': sup, 'predicted': tp + fp, 'recall': tp / sup if sup else None, 'precision': tp / (tp + fp) if tp + fp else None, 'f1': 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None,
                      'step_accuracy': (sum(r['step_correct'] for r in results if r['truth_type'] == t) / sup) if sup else None}
    present = [t for t in per if per[t]['support']]; ce = [r['coordinate_error'] for r in results if r.get('coordinate_error') is not None]
    return {'n': n, 'episodes': len(eps), 'strict_validity': sum(r['valid'] for r in results) / n, 'action_type_accuracy': sum(r['type_correct'] for r in results) / n,
            'balanced_accuracy': float(np.mean([per[t]['recall'] for t in present])), 'macro_f1': float(np.mean([per[t]['f1'] or 0.0 for t in present])), 'step_accuracy': sum(r['step_correct'] for r in results) / n,
            'episode_macro_step_accuracy': float(np.mean([np.mean([r['step_correct'] for r in rs]) for rs in eps.values()])),
            'coordinate_error_mean_when_both_pointer': float(np.mean(ce)) if ce else None, 'coordinate_error_median': float(np.median(ce)) if ce else None, 'pointer_pairs': len(ce), 'per_action': per,
            'by_probe_cell': {c: {'n': sum(r.get('probe_cell') == c for r in results), 'step_accuracy': float(np.mean([r['step_correct'] for r in results if r.get('probe_cell') == c])),
                                  'action_type_accuracy': float(np.mean([r['type_correct'] for r in results if r.get('probe_cell') == c]))} for c in sorted({r.get('probe_cell') for r in results} - {None})},
            'metric_scope': f'offline single-reference step matching; pointer tolerance {RADIUS} normalised; not a benchmark action-matching score'}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--condition', choices=['screen', 'goal_history', 'step', 'goal'], required=True); ap.add_argument('--mode', choices=['smoke', 'run', 'zeroshot'], required=True)
    ap.add_argument('--seed', type=int, default=20261125); ap.add_argument('--out', type=pathlib.Path, required=True); ap.add_argument('--passes', type=int, default=2); ap.add_argument('--train-file', default='train_subset.jsonl')
    args = ap.parse_args(); assert os.environ.get('GUI_GPU_LEASE'), 'GPU lease required'
    assert torch.cuda.device_count() == 1, 'exactly one visible GPU expected'
    dest = args.out; dest.mkdir(parents=True, exist_ok=False); seed = args.seed
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed); torch.cuda.manual_seed_all(seed); torch.set_num_threads(2)
    registry = json.loads((ROOT / 'experiments/gui_factory/registry/encoders.json').read_text())['encoders'][0]
    for f in registry['files']: assert sha(MODEL / f['path']) == f['sha256']
    log('Pinned model hashes verified')
    man = json.loads((HERE / 'data/manifest.json').read_text()); assert man['test_split_read'] is False
    load = lambda n: [json.loads(l) for l in (HERE / 'data' / n).read_text().splitlines()]
    for n in (args.train_file, 'eval_validation.jsonl', 'eval_probe_labelled.jsonl'): assert sha(HERE / 'data' / n) == man['files'][n]['sha256'], 'data file changed: ' + n
    train = load(args.train_file); evals = {'validation': load('eval_validation.jsonl'), 'probe_labelled': load('eval_probe_labelled.jsonl')}
    smoke = args.mode == 'smoke'
    if smoke: train = train[:16]; evals = {k: v[:6] for k, v in evals.items()}
    # fixed validation-loss subset: deterministic episode round-robin over the official validation pool (as in B1)
    groups = collections.defaultdict(list)
    for r in sorted(evals['validation'], key=lambda r: hashlib.sha256(r['source_id'].encode()).hexdigest()): groups[r['episode_id']].append(r)
    loss_set = []; want = 4 if smoke else 128
    while groups and len(loss_set) < want:
        for ep in sorted(list(groups)):
            loss_set.append(groups[ep].pop(0))
            if not groups[ep]: del groups[ep]
            if len(loss_set) >= want: break
    accum = 4; exposures = (8 if smoke else args.passes * len(train)); steps = math.ceil(exposures / accum) if args.mode != 'zeroshot' else 0
    rng = random.Random(seed); schedule = []
    while len(schedule) < exposures:
        idx = list(range(len(train))); rng.shuffle(idx); schedule.extend(idx)
    schedule = schedule[:exposures]
    conf = {'mode': args.mode, 'condition': args.condition, 'seed': seed, 'steps': steps, 'gradient_accumulation': accum, 'batch_size': 1, 'learning_rate': 2e-4, 'optimizer': 'AdamW', 'weight_decay': .01,
            'warmup_steps': max(1, round(.01 * steps)) if steps else 0, 'max_pixels': 448 * 28 * 28, 'min_pixels': 64 * 28 * 28, 'lora': {'r': 8, 'alpha': 16, 'dropout': 0, 'target_modules': ['q_proj', 'v_proj']},
            'model_revision': registry['revision'], 'system_prompt_sha256': hashlib.sha256(SYSTEM.encode()).hexdigest(), 'source_code_sha256': sha(__file__), 'data_manifest_sha256': sha(HERE / 'data/manifest.json'),
            'train_rows': len(train), 'image_exposure_budget': len(schedule) if steps else 0, 'schedule_sha256': hashlib.sha256(dumps([train[i]['source_id'] for i in schedule]).encode()).hexdigest(),
            'validation_loss_ids_sha256': hashlib.sha256(dumps([r['source_id'] for r in loss_set]).encode()).hexdigest(), 'checkpoint_rule': 'final checkpoint only; no selection by validation loss', 'final_test_used': False,
            'visible_gpu': os.environ.get('CUDA_VISIBLE_DEVICES'), 'lease': os.environ.get('GUI_GPU_LEASE'), 'lease_job': os.environ.get('GUI_GPU_LEASE_JOB')}
    save(dest / 'config.json', conf)
    processor = AutoProcessor.from_pretrained(MODEL, local_files_only=True, min_pixels=conf['min_pixels'], max_pixels=conf['max_pixels'])
    base = Qwen2_5_VLForConditionalGeneration.from_pretrained(MODEL, local_files_only=True, torch_dtype=torch.bfloat16, attn_implementation='sdpa', device_map={'': 'cuda:0'})
    if args.mode == 'zeroshot': model = base
    else:
        model = get_peft_model(base, LoraConfig(r=8, lora_alpha=16, lora_dropout=0, target_modules=['q_proj', 'v_proj'], task_type='CAUSAL_LM'))
        assert all('lora_' in n for n, p in model.named_parameters() if p.requires_grad)
        model.config.use_cache = False; model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant': False})
        opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=2e-4, weight_decay=.01); sched = get_linear_schedule_with_warmup(opt, conf['warmup_steps'], steps)
        log(f'Model ready: trainable_parameters={sum(p.numel() for p in model.parameters() if p.requires_grad)}')

    def batch(r, labels=True):
        messages = [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': [{'type': 'image'}, {'type': 'text', 'text': user_text(r, args.condition)}]}]
        prefix = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        image = Image.open(ROOT / r['screenshot']).convert('RGB')
        pb = processor(text=[prefix], images=[image], return_tensors='pt')
        if not labels: return {k: v.to('cuda') for k, v in pb.items()}
        full = prefix + dumps(r['target']) + '<|im_end|>\n'
        b = processor(text=[full], images=[image], return_tensors='pt'); n = pb['input_ids'].shape[1]
        assert torch.equal(pb['input_ids'], b['input_ids'][:, :n]), 'label prefix mismatch'
        b['labels'] = b['input_ids'].clone(); b['labels'][:, :n] = -100
        assert b['input_ids'].shape[1] < 2048 and (b['labels'] != -100).sum() > 0
        return {k: v.to('cuda') for k, v in b.items()}

    def validation():
        model.eval(); total = tokens = 0
        with torch.no_grad():
            for r in loss_set:
                b = batch(r); n = int((b['labels'] != -100).sum()); total += float(model(**b).loss) * n; tokens += n
        model.train(); return total / tokens

    def generation(name, rows):
        model.eval(); results = []; t0 = time.monotonic()
        with torch.no_grad(), (dest / f'predictions_{name}.jsonl').open('w') as f:
            for r in rows:
                b = batch(r, False); ids = model.generate(**b, max_new_tokens=96, do_sample=False, use_cache=True)
                raw = processor.batch_decode(ids[:, b['input_ids'].shape[1]:], skip_special_tokens=True)[0]
                e = {'source_id': r['source_id'], 'episode_id': r['episode_id'], 'truth_type': r['target']['action'], 'raw_output': raw, 'prompt_tokens': int(b['input_ids'].shape[1])}
                if 'probe_cell' in r: e['probe_cell'] = r['probe_cell']
                try:
                    p = strict(raw); tc, sc, ce = score(p, r['target']); e.update(valid=True, pred_type=p['action'], type_correct=tc, step_correct=sc, coordinate_error=ce, parsed=p)
                except (ValueError, TypeError, KeyError) as err:
                    e.update(valid=False, type_correct=False, step_correct=False, error=str(err)[:200])
                f.write(json.dumps(e, ensure_ascii=False) + '\n'); f.flush(); results.append(e)
        if args.mode != 'zeroshot': model.train()
        s = summarise(results); s['generation_seconds'] = time.monotonic() - t0; return s

    t0 = time.monotonic(); seen_tokens = seen_supervised = 0; curve = []
    if args.mode != 'zeroshot':
        initial = validation(); curve.append({'step': 0, 'validation_loss': initial}); log(f'Initial validation_loss={initial:.6f}')
        model.train(); opt.zero_grad(set_to_none=True); every = 2 if smoke else 250
        with (dest / 'training.jsonl').open('a') as logs, (dest / 'exposures.jsonl').open('a') as ef:
            for step in range(steps):
                losses = []; tick = time.monotonic(); k = min(accum, len(schedule) - step * accum)
                for j in range(k):
                    r = train[schedule[step * accum + j]]; b = batch(r); seen_tokens += int(b['attention_mask'].sum()); seen_supervised += int((b['labels'] != -100).sum())
                    ef.write(json.dumps({'optimizer_step': step + 1, 'microstep': j, 'source_id': r['source_id'], 'screenshot_sha256': r['screenshot_sha256'], 'image_grid_thw': b['image_grid_thw'].cpu().tolist(),
                                         'nonpadding_tokens': int(b['attention_mask'].sum()), 'supervised_tokens': int((b['labels'] != -100).sum())}) + '\n')
                    loss = model(**b).loss
                    if not torch.isfinite(loss): raise ValueError('non-finite loss')
                    (loss / k).backward(); losses.append(float(loss.detach()))
                norm = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); assert torch.isfinite(norm) and float(norm) > 0; opt.step(); sched.step(); opt.zero_grad(set_to_none=True)
                res = {'step': step + 1, 'training_loss': sum(losses) / len(losses), 'gradient_norm': float(norm), 'lr': sched.get_last_lr()[0], 'seconds': time.monotonic() - tick, 'image_exposures': min((step + 1) * accum, len(schedule)),
                       'nonpadding_tokens': seen_tokens, 'supervised_tokens': seen_supervised, 'peak_gpu_memory_bytes': torch.cuda.max_memory_allocated()}
                if (step + 1) % every == 0 or step + 1 == steps:
                    res['validation_loss'] = validation(); curve.append({'step': step + 1, 'validation_loss': res['validation_loss']})
                if (step + 1) % 500 == 0 or step + 1 == steps:
                    cp = dest / f'checkpoint-{step + 1:05d}'; cp.mkdir(exist_ok=False); model.save_pretrained(cp)
                    torch.save({'step': step + 1, 'optimizer': opt.state_dict(), 'scheduler': sched.state_dict(), 'python_rng': random.getstate(), 'numpy_rng': np.random.get_state(), 'torch_rng': torch.get_rng_state(),
                                'cuda_rng': torch.cuda.get_rng_state_all(), 'tokens': seen_tokens, 'supervised_tokens': seen_supervised}, cp / 'state.pt')
                    save(cp / 'manifest.json', {'step': step + 1, 'files': {p.name: sha(p) for p in cp.iterdir() if p.is_file()}})
                logs.write(json.dumps(res) + '\n'); logs.flush()
                if (step + 1) % 25 == 0 or 'validation_loss' in res: log(res)
    train_seconds = time.monotonic() - t0
    metrics = {name: generation(name, rows) for name, rows in evals.items()}
    tl = [json.loads(l)['training_loss'] for l in (dest / 'training.jsonl').read_text().splitlines()] if steps else []
    save(dest / 'result.json', {'completed': True, 'condition': args.condition, 'mode': args.mode, 'seed': seed, 'optimizer_steps': steps, 'image_exposures': len(schedule) if steps else 0, 'nonpadding_tokens': seen_tokens,
                                'supervised_tokens': seen_supervised, 'training_loss_first_50_mean': float(np.mean(tl[:50])) if tl else None, 'training_loss_last_50_mean': float(np.mean(tl[-50:])) if tl else None,
                                'validation_loss_curve': curve, 'final_validation_loss': curve[-1]['validation_loss'] if curve else None, 'metrics': metrics, 'train_seconds': train_seconds,
                                'total_seconds': time.monotonic() - t0, 'peak_gpu_memory_bytes': torch.cuda.max_memory_allocated(), 'test_evaluation': False, 'base_weights_modified': False})
    log('completed ' + args.mode + ' ' + args.condition)


if __name__ == '__main__':
    main()

"""Cross-condition and wrong-instruction inference for the stage-3 checkpoints (no training). Model-side records only: targets are
dropped at load time, as in wrong_instruction/wrong_eval.py; scoring is done afterwards on CPU.
usage: ctx_eval.py PLAN.json JOB_NAME"""
import hashlib, json, os, pathlib, sys, time
import torch
from PIL import Image
import ctx_common as C
import train_masked as T
from transformers import AutoProcessor, Qwen2_5_VLForConditionalGeneration
from peft import PeftModel
HERE = C.HERE; WI = C.RR / 'cross_condition/wrong_instruction'; h = lambda s: hashlib.sha256(s.encode()).hexdigest(); norm = lambda s: ' '.join(s.casefold().split())


def main():
    plan = json.loads(pathlib.Path(sys.argv[1]).read_text()); name = sys.argv[2]; job = plan['jobs'][name]
    assert os.environ.get('GUI_GPU_LEASE') and torch.cuda.device_count() == 1; torch.manual_seed(0); torch.set_num_threads(2)
    for f, want in plan['frozen_sha256'].items(): assert T.sha(HERE / f) == want, 'frozen file changed: ' + f
    run = HERE / 'runs' / job['checkpoint']; deadline = time.time() + 60 * plan.get('wait_minutes', 90)
    while not (run / 'result.json').exists() or not (run / 'wrapper.json').exists():      # the training job for this checkpoint may still be finishing on another GPU
        assert time.time() < deadline, 'checkpoint did not appear: ' + job['checkpoint']; time.sleep(30)
    cp = run / 'checkpoint-02000'; conf = json.loads((run / 'config.json').read_text()); wrap = json.loads((run / 'wrapper.json').read_text()); mode = wrap['mode']
    man = json.loads((cp / 'manifest.json').read_text()); assert man['step'] == 2000 and all(T.sha(cp / n) == v for n, v in man['files'].items()) and json.loads((run / 'result.json').read_text())['completed']
    assert h(T.SYSTEM) == conf['system_prompt_sha256'] and conf['max_pixels'] == 448 * 28 * 28
    rows = []
    for l in (HERE / 'data/eval_validation.jsonl').read_text().splitlines():
        r = json.loads(l); assert r['split'] == 'validation'; rows.append({k: r[k] for k in C.INPUT_FIELDS})   # targets dropped here
    by = {r['source_id']: r for r in rows}
    if plan.get('first'): rows = rows[:plan['first']]
    pairing = json.loads((WI / 'pairing_step_instruction_mismatched.json').read_text()); assert T.sha(WI / 'pairing_step_instruction_mismatched.json') == plan['pairing_sha256']
    out_root = (HERE / plan['out_root']).resolve(); assert HERE / 'evals' in out_root.parents
    processor = AutoProcessor.from_pretrained(T.MODEL, local_files_only=True, min_pixels=conf['min_pixels'], max_pixels=conf['max_pixels'])
    base = Qwen2_5_VLForConditionalGeneration.from_pretrained(T.MODEL, local_files_only=True, torch_dtype=torch.bfloat16, attn_implementation='sdpa', device_map={'': 'cuda:0'})
    model = PeftModel.from_pretrained(base, cp, is_trainable=False); model.eval(); T.log(f'loaded {job["checkpoint"]} true_condition={wrap["true_condition"]}')
    for cell in job['cells']:
        assert cell in C.DESIGN[mode]; allowed, dfield, build = C.CELLS[cell]; dest = out_root / 'predictions' / job['checkpoint'] / cell; dest.mkdir(parents=True, exist_ok=True); pf = dest / 'validation.jsonl'; mf = dest / 'validation.meta.json'
        if mf.exists(): continue
        torch.cuda.reset_peak_memory_stats(); n = nvalid = 0; lat = 0.0; t0 = time.monotonic(); tmp = dest / 'validation.jsonl.partial'
        with torch.no_grad(), tmp.open('w') as f:
            for r in rows:
                d = by[pairing[r['source_id']]] if dfield else None
                if d: assert d['episode_id'] != r['episode_id'] and norm(d[dfield]) != norm(r[dfield])
                text = build({k: r[k] for k in allowed}, d[dfield] if d else None)
                messages = [{'role': 'system', 'content': T.SYSTEM}, {'role': 'user', 'content': [{'type': 'image'}, {'type': 'text', 'text': text}]}]
                prefix = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True); image = Image.open(T.ROOT / r['screenshot']).convert('RGB')
                b = {k: v.to('cuda') for k, v in processor(text=[prefix], images=[image], return_tensors='pt').items()}; tick = time.monotonic()
                ids = model.generate(**b, max_new_tokens=96, do_sample=False, use_cache=True); g = time.monotonic() - tick; lat += g; raw = processor.batch_decode(ids[:, b['input_ids'].shape[1]:], skip_special_tokens=True)[0]
                e = {'source_id': r['source_id'], 'episode_id': r['episode_id'], 'user_text': text, 'user_text_sha256': h(text), 'prompt_sha256': h(prefix), 'raw_output': raw, 'prompt_tokens': int(b['input_ids'].shape[1]), 'generate_seconds': round(g, 4)}
                if d: e.update(donor_source_id=d['source_id'], donor_episode_id=d['episode_id'], donor_text=d[dfield])
                try: e.update(valid=True, parsed=T.strict(raw)); nvalid += 1
                except (ValueError, TypeError, KeyError) as err: e.update(valid=False, error=str(err)[:200])
                f.write(json.dumps(e, ensure_ascii=False) + '\n'); f.flush(); n += 1
        os.replace(tmp, pf)
        T.save(mf, {'run_id': plan['run_id'], 'protocol_version': plan.get('protocol_version', 'ctx-v1'), 'checkpoint': job['checkpoint'], 'true_condition': wrap['true_condition'], 'seed': conf['seed'], 'cell': cell, 'n': n, 'valid_outputs': nvalid,
                    'adapter_sha256': man['files']['adapter_model.safetensors'], 'frozen_sha256': plan['frozen_sha256'], 'predictions_sha256': T.sha(pf), 'wall_seconds': round(time.monotonic() - t0, 1), 'generate_seconds_mean': round(lat / n, 4),
                    'peak_gpu_memory_bytes': torch.cuda.max_memory_allocated(), 'visible_gpu': os.environ.get('CUDA_VISIBLE_DEVICES'), 'lease': os.environ.get('GUI_GPU_LEASE'), 'targets_held_by_this_process': False, 'test_split_read': False})
        T.log(f'cell {job["checkpoint"]}/{cell} n={n} valid={nvalid}')
    T.log('completed ' + name)


if __name__ == '__main__':
    main()

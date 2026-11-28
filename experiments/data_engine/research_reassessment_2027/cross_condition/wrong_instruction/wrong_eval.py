"""Wrong-context inference on EXISTING checkpoints (no training). One process = one checkpoint, several cells.
Model-side records only: this process drops every target field at load time and never scores against a target.
usage: wrong_eval.py PLAN.json JOB_NAME"""
import hashlib, json, os, pathlib, sys, time
import torch
from PIL import Image
HERE = pathlib.Path(__file__).resolve().parent; X = HERE.parent; RR = X.parent; sys.path.insert(0, str(RR / 'lora')); sys.path.insert(0, str(HERE))
import train_masked as T  # noqa: E402  (MODEL, SYSTEM, strict parser, sha, save, log)
import wrong_interventions as W  # noqa: E402
from transformers import AutoProcessor, Qwen2_5_VLForConditionalGeneration  # noqa: E402
from peft import PeftModel  # noqa: E402
norm = lambda s: ' '.join(s.casefold().split()); h = lambda s: hashlib.sha256(s.encode()).hexdigest()


def main():
    plan = json.loads(pathlib.Path(sys.argv[1]).read_text()); name = sys.argv[2]; job = plan['jobs'][name]
    assert os.environ.get('GUI_GPU_LEASE'), 'GPU lease required'; assert torch.cuda.device_count() == 1
    torch.manual_seed(0); torch.set_num_threads(2)
    for f, want in plan['frozen_sha256'].items(): assert T.sha(HERE / f) == want, 'frozen file changed: ' + f
    run = RR / 'lora' / 'runs' / job['checkpoint']; cp = run / 'checkpoint-02000'; conf = json.loads((run / 'config.json').read_text()); trained = conf['condition']
    man = json.loads((cp / 'manifest.json').read_text()); assert man['step'] == 2000 and all(T.sha(cp / n) == v for n, v in man['files'].items()), 'checkpoint hash mismatch'
    assert h(T.SYSTEM) == conf['system_prompt_sha256'] and conf['max_pixels'] == 448 * 28 * 28 and conf['min_pixels'] == 64 * 28 * 28
    dman = json.loads((RR / 'lora/data/manifest.json').read_text()); assert dman['test_split_read'] is False and T.sha(RR / 'lora/data/eval_validation.jsonl') == dman['files']['eval_validation.jsonl']['sha256']
    rows = []
    for l in (RR / 'lora/data/eval_validation.jsonl').read_text().splitlines():
        r = json.loads(l); assert r['split'] == 'validation'; rows.append({k: r[k] for k in W.INPUT_FIELDS})  # targets are dropped here and never held
    by = {r['source_id']: r for r in rows}
    if plan.get('limit_ids'):
        keep = json.loads((X / plan['limit_ids']).read_text())[:plan.get('first') or None]; rows = [by[i] for i in keep]
    out_root = (HERE / plan['out_root']).resolve(); assert HERE / 'runs' in out_root.parents
    processor = AutoProcessor.from_pretrained(T.MODEL, local_files_only=True, min_pixels=conf['min_pixels'], max_pixels=conf['max_pixels'])
    base = Qwen2_5_VLForConditionalGeneration.from_pretrained(T.MODEL, local_files_only=True, torch_dtype=torch.bfloat16, attn_implementation='sdpa', device_map={'': 'cuda:0'})
    model = PeftModel.from_pretrained(base, cp, is_trainable=False); model.eval()
    T.log(f'loaded {job["checkpoint"]} adapter={man["files"]["adapter_model.safetensors"][:12]} trained={trained} gpu={os.environ.get("CUDA_VISIBLE_DEVICES")}')
    allowed = dict(W.DESIGN[trained])
    for cell in job['cells']:
        assert cell in allowed, f'{cell} is not in the design for {trained}'; layout, field, scheme, _ = W.CELLS[cell]
        pf_ = HERE / f'pairing_{field}_{scheme}.json'; pairing = json.loads(pf_.read_text())
        dest = out_root / 'predictions' / job['checkpoint'] / cell; dest.mkdir(parents=True, exist_ok=True); pf = dest / 'validation.jsonl'; mf = dest / 'validation.meta.json'
        if mf.exists(): T.log(f'skip existing {pf}'); continue
        torch.cuda.reset_peak_memory_stats(); n = 0; t0 = time.monotonic(); lat = 0.0; nvalid = 0; tmp = dest / 'validation.jsonl.partial'
        with torch.no_grad(), tmp.open('w') as f:
            for r in rows:
                d = by[pairing[r['source_id']]]; assert d['episode_id'] != r['episode_id'] and norm(d[field]) != norm(r[field])
                text = W.user_text(cell, r, d)
                messages = [{'role': 'system', 'content': T.SYSTEM}, {'role': 'user', 'content': [{'type': 'image'}, {'type': 'text', 'text': text}]}]
                prefix = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True); image = Image.open(T.ROOT / r['screenshot']).convert('RGB')
                b = {k: v.to('cuda') for k, v in processor(text=[prefix], images=[image], return_tensors='pt').items()}; tick = time.monotonic()
                ids = model.generate(**b, max_new_tokens=96, do_sample=False, use_cache=True); g = time.monotonic() - tick; lat += g
                raw = processor.batch_decode(ids[:, b['input_ids'].shape[1]:], skip_special_tokens=True)[0]
                e = {'source_id': r['source_id'], 'episode_id': r['episode_id'], 'donor_source_id': d['source_id'], 'donor_episode_id': d['episode_id'], 'donor_field': field, 'donor_text': d[field], 'recipient_own_text_sha256': h(r[field]),
                     'user_text': text, 'user_text_sha256': h(text), 'prompt_sha256': h(prefix), 'screenshot_sha256': r['screenshot_sha256'], 'raw_output': raw, 'prompt_tokens': int(b['input_ids'].shape[1]),
                     'new_tokens': int(ids.shape[1] - b['input_ids'].shape[1]), 'image_grid_thw': b['image_grid_thw'].cpu().tolist(), 'generate_seconds': round(g, 4)}
                try: e.update(valid=True, parsed=T.strict(raw)); nvalid += 1
                except (ValueError, TypeError, KeyError) as err: e.update(valid=False, error=str(err)[:200])
                f.write(json.dumps(e, ensure_ascii=False) + '\n'); f.flush(); n += 1
        os.replace(tmp, pf)
        T.save(mf, {'run_id': plan['run_id'], 'protocol_version': 'wi-v1', 'checkpoint': job['checkpoint'], 'trained_condition': trained, 'seed': conf['seed'], 'cell': cell, 'layout': layout, 'layout_status': allowed[cell], 'donor_field': field,
                    'pairing_scheme': scheme, 'pairing_file': pf_.name, 'pairing_sha256': T.sha(pf_), 'eval': 'validation', 'n': n, 'subset': plan.get('limit_ids'), 'first': plan.get('first'), 'adapter_sha256': man['files']['adapter_model.safetensors'],
                    'config_sha256': T.sha(run / 'config.json'), 'system_prompt_sha256': h(T.SYSTEM), 'frozen_sha256': plan['frozen_sha256'], 'train_masked_sha256': T.sha(T.__file__), 'predictions_sha256': T.sha(pf),
                    'data_manifest_sha256': conf['data_manifest_sha256'], 'decoding': {'max_new_tokens': 96, 'do_sample': False, 'use_cache': True, 'batch_size': 1}, 'wall_seconds': round(time.monotonic() - t0, 1),
                    'generate_seconds_mean': round(lat / n, 4), 'valid_outputs': nvalid, 'peak_gpu_memory_bytes': torch.cuda.max_memory_allocated(), 'visible_gpu': os.environ.get('CUDA_VISIBLE_DEVICES'), 'lease': os.environ.get('GUI_GPU_LEASE'),
                    'lease_job': os.environ.get('GUI_GPU_LEASE_JOB'), 'targets_held_by_this_process': False, 'test_split_read': False})
        T.log(f'cell {job["checkpoint"]}/{cell} n={n} valid={nvalid} wall={time.monotonic() - t0:.0f}s')
    T.log('completed ' + name)


if __name__ == '__main__':
    main()

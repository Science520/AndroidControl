"""Cross-condition inference for the GUIOdyssey checkpoints. Same loop as cross_condition/cross_eval.py (frozen, not edited) with the
GUIOdyssey prompt/action set (go_common) and this directory's runs and data. Text interventions come from the frozen interventions.py.
usage: cross_eval_go.py PLAN.json JOB_NAME"""
import hashlib, json, os, pathlib, sys, time
import torch
from PIL import Image
import go_common
T = go_common.patch(); HERE = go_common.HERE
import interventions as IV  # noqa: E402  (frozen file in cross_condition/)
from transformers import AutoProcessor, Qwen2_5_VLForConditionalGeneration  # noqa: E402
from peft import PeftModel  # noqa: E402


def main():
    plan = json.loads(pathlib.Path(sys.argv[1]).read_text()); name = sys.argv[2]; job = plan['jobs'][name]
    assert os.environ.get('GUI_GPU_LEASE') and torch.cuda.device_count() == 1; torch.manual_seed(0); torch.set_num_threads(2)
    run = HERE / 'runs' / job['checkpoint']; cp = run / 'checkpoint-02000'; conf = json.loads((run / 'config.json').read_text()); trained = conf['condition']
    man = json.loads((cp / 'manifest.json').read_text()); assert man['step'] == 2000 and all(T.sha(cp / n) == h for n, h in man['files'].items())
    assert hashlib.sha256(T.SYSTEM.encode()).hexdigest() == conf['system_prompt_sha256'] and conf['max_pixels'] == 448 * 28 * 28
    dman = json.loads((HERE / 'data/manifest.json').read_text()); assert dman['test_split_read'] is False and T.sha(HERE / 'data/manifest.json') == conf['data_manifest_sha256']
    rows = [json.loads(l) for l in (HERE / 'data/eval_validation.jsonl').read_text().splitlines()]; assert T.sha(HERE / 'data/eval_validation.jsonl') == dman['files']['eval_validation.jsonl']['sha256']
    if plan.get('first'): rows = rows[:plan['first']]
    out_root = (HERE / plan['out_root']).resolve(); assert HERE in out_root.parents
    processor = AutoProcessor.from_pretrained(T.MODEL, local_files_only=True, min_pixels=conf['min_pixels'], max_pixels=conf['max_pixels'])
    base = Qwen2_5_VLForConditionalGeneration.from_pretrained(T.MODEL, local_files_only=True, torch_dtype=torch.bfloat16, attn_implementation='sdpa', device_map={'': 'cuda:0'})
    model = PeftModel.from_pretrained(base, cp, is_trainable=False); model.eval(); T.log(f'loaded {job["checkpoint"]} trained={trained}')
    for iid in job['cells']:
        dest = out_root / job['checkpoint'] / iid; dest.mkdir(parents=True, exist_ok=True); pf = dest / 'validation.jsonl'; mf = dest / 'validation.meta.json'
        if mf.exists(): continue
        torch.cuda.reset_peak_memory_stats(); results = []; t0 = time.monotonic(); tmp = dest / 'validation.jsonl.partial'
        with torch.no_grad(), tmp.open('w') as f:
            for r in rows:
                text = IV.user_text(r, iid); messages = [{'role': 'system', 'content': T.SYSTEM}, {'role': 'user', 'content': [{'type': 'image'}, {'type': 'text', 'text': text}]}]
                prefix = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True); image = Image.open(T.ROOT / r['screenshot']).convert('RGB')
                b = {k: v.to('cuda') for k, v in processor(text=[prefix], images=[image], return_tensors='pt').items()}; tick = time.monotonic()
                ids = model.generate(**b, max_new_tokens=96, do_sample=False, use_cache=True); lat = time.monotonic() - tick; raw = processor.batch_decode(ids[:, b['input_ids'].shape[1]:], skip_special_tokens=True)[0]
                e = {'source_id': r['source_id'], 'episode_id': r['episode_id'], 'truth_type': r['target']['action'], 'raw_output': raw, 'prompt_tokens': int(b['input_ids'].shape[1]), 'user_text': text, 'generate_seconds': round(lat, 4)}
                try:
                    p = T.strict(raw); tc, sc, ce = T.score(p, r['target']); e.update(valid=True, pred_type=p['action'], type_correct=tc, step_correct=sc, coordinate_error=ce, parsed=p)
                except (ValueError, TypeError, KeyError) as err: e.update(valid=False, type_correct=False, step_correct=False, error=str(err)[:200])
                f.write(json.dumps(e, ensure_ascii=False) + '\n'); f.flush(); results.append(e)
        os.replace(tmp, pf); s = T.summarise(results)
        T.save(mf, {'dataset': 'gui_odyssey', 'checkpoint': job['checkpoint'], 'trained_condition': trained, 'seed': conf['seed'], 'inference': iid, 'native': IV.NATIVE[trained] == iid, 'n': len(rows), 'adapter_sha256': man['files']['adapter_model.safetensors'],
                    'interventions_sha256': T.sha(pathlib.Path(IV.__file__)), 'cross_eval_go_sha256': T.sha(__file__), 'go_common_sha256': T.sha(go_common.__file__), 'predictions_sha256': T.sha(pf), 'wall_seconds': round(time.monotonic() - t0, 1),
                    'generate_seconds_mean': round(sum(x['generate_seconds'] for x in results) / len(results), 4), 'peak_gpu_memory_bytes': torch.cuda.max_memory_allocated(), 'visible_gpu': os.environ.get('CUDA_VISIBLE_DEVICES'), 'lease': os.environ.get('GUI_GPU_LEASE'), 'test_split_read': False, 'metrics': s})
        T.log(f'cell {job["checkpoint"]}/{iid} n={len(rows)} step={s["step_accuracy"]:.4f} valid={s["strict_validity"]:.4f}')
    T.log('completed ' + name)


if __name__ == '__main__':
    main()

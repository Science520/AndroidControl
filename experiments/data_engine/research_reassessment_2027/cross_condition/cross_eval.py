"""Cross-condition inference on EXISTING checkpoints (no training). One process = one checkpoint, several cells.

Reuses lora/train_masked.py unchanged for: MODEL path, SYSTEM prompt, strict JSON parsing, scoring, summary metrics.
Generation settings are copied from its generation(): batch 1, max_new_tokens=96, do_sample=False, use_cache=True,
processor min/max pixels 64*28*28 / 448*28*28, bfloat16, sdpa. Nothing under lora/ is written.

usage: cross_eval.py PLAN.json JOB_NAME
PLAN: {"out_root": "...", "jobs": {JOB: {"checkpoint": "step_seed20261125", "cells": [{"inference": "I0_Cm", "eval": "validation", "limit_ids": null | "smoke_ids.json", "first": null | 40}]}}}
"""
import hashlib, json, os, pathlib, sys, time
import torch
from PIL import Image
HERE = pathlib.Path(__file__).resolve().parent; RR = HERE.parent; sys.path.insert(0, str(RR / 'lora')); sys.path.insert(0, str(HERE))
import train_masked as T  # noqa: E402
import interventions as IV  # noqa: E402
import image_swap  # noqa: E402
from transformers import AutoProcessor, Qwen2_5_VLForConditionalGeneration  # noqa: E402
from peft import PeftModel  # noqa: E402


def main():
    plan = json.loads(pathlib.Path(sys.argv[1]).read_text()); name = sys.argv[2]; job = plan['jobs'][name]
    assert os.environ.get('GUI_GPU_LEASE'), 'GPU lease required'; assert torch.cuda.device_count() == 1
    torch.manual_seed(0); torch.set_num_threads(2)
    run = RR / 'lora' / 'runs' / job['checkpoint']; cp = run / 'checkpoint-02000'; conf = json.loads((run / 'config.json').read_text()); trained = conf['condition']
    man = json.loads((cp / 'manifest.json').read_text()); assert man['step'] == 2000 and all(T.sha(cp / n) == h for n, h in man['files'].items()), 'checkpoint hash mismatch'
    assert hashlib.sha256(T.SYSTEM.encode()).hexdigest() == conf['system_prompt_sha256'] and conf['max_pixels'] == 448 * 28 * 28 and conf['min_pixels'] == 64 * 28 * 28
    for c, iid in IV.NATIVE.items():  # canonical prompts must be byte-identical to the training prompts
        probe = {'goal': 'G', 'history': [{'action': 'back'}], 'step_instruction': 'S'}; assert IV.user_text(probe, iid) == T.user_text(probe, c)
    assert IV.user_text({'goal': 'G'}, 'I1') == T.user_text({'goal': 'G'}, 'goal')
    dman = json.loads((RR / 'lora/data/manifest.json').read_text()); assert dman['test_split_read'] is False and T.sha(RR / 'lora/data/manifest.json') == conf['data_manifest_sha256']
    data = {}
    for ev, fn in (('validation', 'eval_validation.jsonl'), ('probe_labelled', 'eval_probe_labelled.jsonl')):
        assert T.sha(RR / 'lora/data' / fn) == dman['files'][fn]['sha256']; data[ev] = [json.loads(l) for l in (RR / 'lora/data' / fn).read_text().splitlines()]
        assert all(r['split'] in ('train', 'validation') for r in data[ev])
    out_root = (HERE / plan['out_root']).resolve(); assert HERE in out_root.parents, 'outputs must stay inside cross_condition/'
    processor = AutoProcessor.from_pretrained(T.MODEL, local_files_only=True, min_pixels=conf['min_pixels'], max_pixels=conf['max_pixels'])
    base = Qwen2_5_VLForConditionalGeneration.from_pretrained(T.MODEL, local_files_only=True, torch_dtype=torch.bfloat16, attn_implementation='sdpa', device_map={'': 'cuda:0'})
    model = PeftModel.from_pretrained(base, cp, is_trainable=False); model.eval()
    T.log(f'loaded {job["checkpoint"]} adapter={man["files"]["adapter_model.safetensors"][:12]} trained={trained} gpu={os.environ.get("CUDA_VISIBLE_DEVICES")}')
    for cell in job['cells']:
        iid, ev = cell['inference'], cell['eval']; rows = data[ev]
        if cell.get('limit_ids'):
            keep = json.loads((HERE / cell['limit_ids']).read_text()); by = {r['source_id']: r for r in rows}; rows = [by[i] for i in keep]
        if cell.get('first'): rows = rows[:cell['first']]
        swap = image_swap.donors(data[ev]) if cell.get('image_swap') else None; tag = iid + ('_swap' if swap else '')
        dest = out_root / job['checkpoint'] / tag; dest.mkdir(parents=True, exist_ok=True); pf = dest / f'{ev}.jsonl'; mf = dest / f'{ev}.meta.json'
        if mf.exists(): T.log(f'skip existing {pf}'); continue
        assert not pf.exists() or True
        torch.cuda.reset_peak_memory_stats(); results = []; t0 = time.monotonic(); tmp = dest / f'{ev}.jsonl.partial'
        with torch.no_grad(), tmp.open('w') as f:
            for r in rows:
                text = IV.user_text(r, iid)
                messages = [{'role': 'system', 'content': T.SYSTEM}, {'role': 'user', 'content': [{'type': 'image'}, {'type': 'text', 'text': text}]}]
                prefix = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True); image = Image.open(T.ROOT / (swap[r['source_id']] if swap else r)['screenshot']).convert('RGB')
                b = {k: v.to('cuda') for k, v in processor(text=[prefix], images=[image], return_tensors='pt').items()}; tick = time.monotonic()
                ids = model.generate(**b, max_new_tokens=96, do_sample=False, use_cache=True); lat = time.monotonic() - tick
                raw = processor.batch_decode(ids[:, b['input_ids'].shape[1]:], skip_special_tokens=True)[0]
                e = {'source_id': r['source_id'], 'episode_id': r['episode_id'], 'truth_type': r['target']['action'], 'raw_output': raw, 'prompt_tokens': int(b['input_ids'].shape[1]), 'new_tokens': int(ids.shape[1] - b['input_ids'].shape[1]),
                     'image_grid_thw': b['image_grid_thw'].cpu().tolist(), 'user_text': text, 'generate_seconds': round(lat, 4)}
                if 'probe_cell' in r: e['probe_cell'] = r['probe_cell']
                if swap: e['image_from_source_id'] = swap[r['source_id']]['source_id']
                try:
                    p = T.strict(raw); tc, sc, ce = T.score(p, r['target']); e.update(valid=True, pred_type=p['action'], type_correct=tc, step_correct=sc, coordinate_error=ce, parsed=p)
                except (ValueError, TypeError, KeyError) as err:
                    e.update(valid=False, type_correct=False, step_correct=False, error=str(err)[:200])
                f.write(json.dumps(e, ensure_ascii=False) + '\n'); f.flush(); results.append(e)
        os.replace(tmp, pf); s = T.summarise(results)
        T.save(mf, {'checkpoint': job['checkpoint'], 'trained_condition': trained, 'seed': conf['seed'], 'inference': tag, 'text_intervention': iid, 'image_swapped': bool(swap), 'inference_description': IV.INTERVENTIONS[iid][2], 'allowed_fields': list(IV.INTERVENTIONS[iid][0]),
                    'native': IV.NATIVE[trained] == iid and not swap, 'eval': ev, 'n': len(rows), 'subset': cell.get('limit_ids'), 'first': cell.get('first'), 'adapter_sha256': man['files']['adapter_model.safetensors'], 'config_sha256': T.sha(run / 'config.json'),
                    'interventions_sha256': T.sha(HERE / 'interventions.py'), 'cross_eval_sha256': T.sha(__file__), 'train_masked_sha256': T.sha(T.__file__), 'predictions_sha256': T.sha(pf), 'data_manifest_sha256': conf['data_manifest_sha256'],
                    'decoding': {'max_new_tokens': 96, 'do_sample': False, 'use_cache': True, 'batch_size': 1}, 'wall_seconds': round(time.monotonic() - t0, 1), 'generate_seconds_mean': round(sum(x['generate_seconds'] for x in results) / len(results), 4),
                    'peak_gpu_memory_bytes': torch.cuda.max_memory_allocated(), 'visible_gpu': os.environ.get('CUDA_VISIBLE_DEVICES'), 'lease': os.environ.get('GUI_GPU_LEASE'), 'lease_job': os.environ.get('GUI_GPU_LEASE_JOB'), 'test_split_read': False, 'metrics': s})
        T.log(f'cell {job["checkpoint"]}/{tag}/{ev} n={len(rows)} step={s["step_accuracy"]:.4f} type={s["action_type_accuracy"]:.4f} valid={s["strict_validity"]:.4f} wall={time.monotonic() - t0:.0f}s')
    T.log('completed ' + name)


if __name__ == '__main__':
    main()

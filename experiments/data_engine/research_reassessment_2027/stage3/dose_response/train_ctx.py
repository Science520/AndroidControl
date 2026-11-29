"""Stage-3 training run: lora/train_masked.py's main() with a per-example prompt (see ctx_common.py) and this directory's data and runs.
Everything else (model revision, LoRA, optimizer, schedule, budget, pixel limits, decoding, in-run evaluation) is train_masked's.
usage: train_ctx.py --ctx mix50|mix25|mix75|lowlevel --mode smoke|run --seed S --out DIR"""
import hashlib, json, pathlib, sys
import ctx_common as C
import train_masked as T
i = sys.argv.index('--ctx'); ctx = sys.argv[i + 1]; del sys.argv[i:i + 2]; mode = 'lowlevel' if ctx == 'lowlevel' else 'mix'; assert ctx in ('mix25', 'mix50', 'mix75', 'lowlevel')
_out = pathlib.Path(sys.argv[sys.argv.index('--out') + 1]); _plog = _out.parent / (_out.name + '.prompts.jsonl'); _build = C.train_text(mode); _n = [0]
def _logged(r, condition):
    # logging only: records, for every prompt handed to train_masked (training batches, loss checks and in-run evaluation, in call order), which row it was built from and its hash
    text = _build(r, condition)
    with _plog.open('a') as f: f.write(json.dumps({'n': _n[0], 'source_id': r['source_id'], 'split': r.get('split'), 'ctx_step': r.get('ctx_step'), 'user_text_sha256': hashlib.sha256(text.encode()).hexdigest(), 'chars': len(text)}) + '\n')
    _n[0] += 1; return text
T.user_text = _logged; T.HERE = C.HERE; sys.argv += ['--condition', 'step', '--train-file', f'train_{ctx}.jsonl']
if __name__ == '__main__':
    T.main(); out = pathlib.Path(sys.argv[sys.argv.index('--out') + 1]); sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
    (out / 'wrapper.json').write_text(json.dumps({'true_condition': ctx, 'mode': mode, 'note': "config.json says condition 'step' because train_masked only knows its own names; this file is authoritative",
                                                  'train_ctx_sha256': sha(__file__), 'ctx_common_sha256': sha(C.__file__), 'train_masked_sha256': sha(T.__file__), 'prompt_log': _plog.name, 'in_run_evaluation_prompt': 'I4 (goal + history + instruction)' if mode == 'lowlevel' else 'I3 (instruction shown)'}, indent=1))

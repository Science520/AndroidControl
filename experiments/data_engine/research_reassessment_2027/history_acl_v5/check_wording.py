"""Audit candidate binding sentences offline. No model weights or GPU needed."""
import csv
import hashlib
from pathlib import Path
from tokenizers import Tokenizer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
MODELS = {
    '3B': ROOT / 'experiments/remote_a100/runtime/models/qwen25_vl_3b/66285546d2b821cf421d4f5eb2576359d3770cd3',
    '9B': HERE.parent / 'history_transfer_20261216/private/model/c202236235762e1c871ad0ccb60c8ee5ba337b9a',
}
FRAMES = ['your answer', 'your reply', 'your response', 'your output']
SENTENCES = {f'{pos}{j}': sentence
             for j, frame in enumerate(FRAMES, 1)
             for pos, sentence in [('L', f'In {frame}, replace KEY with "{{key}}".'),
                                   ('E', f'Replace KEY with "{{key}}" in {frame}.')]}
SENTENCES['P'] = 'Use "{key}" in place of KEY in the reply.'


def main():
    rows = []
    for model, path in MODELS.items():
        path = path / 'tokenizer.json'
        tok = Tokenizer.from_file(str(path))
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        print(f'Loaded {model} tokenizer sha256={digest}', flush=True)
        for name, template in SENTENCES.items():
            def encode(key, ctx='{}'):
                return tok.encode(ctx.format(template.format(key=key)), add_special_tokens=False)
            pos = {'E': 5, 'L': 9, 'P': 3}[name[0]]
            length = 12 if name == 'P' else 10
            a, b = encode('action'), encode('kind')
            assert len(a.ids) == len(b.ids) == length
            assert a.tokens[pos-1] == 'action' and b.tokens[pos-1] == 'kind'
            assert [i for i, (x, y) in enumerate(zip(a.ids, b.ids), 1) if x != y] == [pos]
            ctx = 'Choose the next action.\n{}<|im_end|>\n'
            for k in ['action', 'kind']:
                assert encode(k, ctx).ids == (tok.encode(ctx.split('{}')[0], add_special_tokens=False).ids
                                            + encode(k).ids + tok.encode(ctx.split('{}')[1], add_special_tokens=False).ids)
            rows.append(dict(model=model, version=name, sentence=template, length=length,
                             key_position_1based=pos, tokenizer_sha256=digest))
        print(f'{model} passed all {len(SENTENCES)} templates and both key substitutions', flush=True)
    with (HERE / 'wording.csv').open('w', newline='') as f:
        out = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        out.writeheader()
        out.writerows(rows)
    print(f'Wrote {len(rows)} tokenizer checks. Full chat-template checks still required for each model.')


if __name__ == '__main__':
    main()

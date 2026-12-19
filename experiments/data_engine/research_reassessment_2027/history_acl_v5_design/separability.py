"""Check for reversals of close vs continue at identical local token branches.
Only paired responses within each v4 fit at c=.50, no prediction across fits.
"""
from collections import Counter, defaultdict
import hashlib
import json
from paired_audit import (DATA, V4, MODELS, SEEDS, KEY, NEEDS, Tokenizer,
                          read, classify, log, save)


def continuation(raw, typ, key, ids, tok, row):
    if typ not in NEEDS:
        return None
    prefix = '{"' + key + '":"' + typ
    close = prefix+'"}'
    branch = prefix+'","'
    if not ((row["M"] and raw == close) or (not row["I"] and raw.startswith(branch))):
        return None
    tokens = tok.encode(prefix, add_special_tokens=False).ids
    if tokens != ids[:len(tokens)] or len(ids) <= len(tokens):
        return None
    return (typ, tuple(tokens), ids[len(tokens)], row["M"])


def outputs(code, seed_index, tok, ends, manifest, locked, pairs, cases):
    s = seed_index
    name = f"acl4_{code}50_1_{s}"
    launch = DATA / (code+"50-1")
    assert read(launch / "launch.json")["tasks"][name]["seed"] == SEEDS[s]
    filename = name+".metrics"
    scores = read(DATA / filename, manifest["metrics"][filename])
    inputs = read(DATA / code, locked["private/"+code])
    observations = {}
    with (launch / name / "outputs").open() as f:
        for line, x, r in zip(f, inputs, scores, strict=True):
            i, k, donor = x["i"], x["cell"], x["donor"]
            if k[0] != "T" or k[-1] not in "bp":
                continue
            assert (i, k, donor) == (r["i"], r["cell"], r["donor"])
            assert x["sha"] == cases[i]["sha"]
            assert (code != "matched" and donor is None) or (code == "matched" and donor == pairs[i])
            digest, ids, raw = json.loads(line)
            buf = json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
            assert hashlib.sha256(buf).hexdigest() == digest and tok.decode(ids) == raw
            key = KEY[k[2]]
            typ = classify(raw, key, ids[-1] not in ends, r)
            part = continuation(raw, typ, key, ids, tok, r)
            # Group by actual IDs from the numbered log header through the generation prompt.
            marker = tok.encode('Previous actions:\n', add_special_tokens=False).ids
            p = x["ids"]
            start = next(j for j in range(len(p)-len(marker), -1, -1)
                         if p[j:j+len(marker)] == marker)
            assert (i,k[:3]) not in observations
            observations[i,k[:3]] = (tuple(p[start:]),part)
    assert len(observations) == (318 if code == "matched" else len(cases)*4)
    return observations


def test(pairs, s, code, axis):
    counts = defaultdict(Counter)
    n = eligible = 0
    for (a, u), (b, v) in pairs:
        n += 1
        assert a != b
        if u is None or v is None or u[:2] != v[:2]:
            continue
        eligible += 1
        if u[-1] == v[-1]:
            continue
        assert u[2] != v[2]
        # Same ordered suffixes, action token prefix, closing and continuation tokens.
        # Sort by suffix to put opposite directions into the same bucket.
        if b < a:
            a,b,u,v = b,a,v,u
        close_id, more_id = (u[2], v[2]) if u[-1] else (v[2], u[2])
        counts[a,b,u[:2],close_id,more_id][u[-1]] += 1
    flips = sum(sum(c.values()) for c in counts.values())
    bound = sum(min(c[0],c[1]) for c in counts.values())
    mixed = sum(len(c)==2 for c in counts.values())
    return dict(sample=code, seed=SEEDS[s], contrast=axis, all_pairs=n, same_prefix_eligible=eligible,
                branch_flips=flips, flip_groups=len(counts), reversal_groups=mixed,
                min_pair_errors=bound)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    manifest = read(DATA / "complete.json")
    locked = read(V4 / "EVAL_LOCK.json")["hashes"]
    pairs = {int(k): v for k, v in read(DATA / "pairs", locked["private/pairs"]).items()}
    tok = Tokenizer.from_file(str(MODELS["3B"] / "tokenizer.json"))
    ends = set(read(MODELS["3B"] / "generation_config.json")["eos_token_id"])
    log("Testing a fixed ranking of local suffixes at c=.50. Raw strings are never exported.")
    report = []
    for code in ("Nb","Np","Eb"):
        path = code[0]+".cases"
        cases = read(DATA / path, locked["private/"+path])
        for s in range(3):
            def load(f):
                return outputs(f,s,tok,ends,manifest,locked,pairs,cases)
            obs = load(code)
            for o in "ak":
                comparisons = [(obs[i,"Ta"+o],obs[i,"Tk"+o]) for i in range(len(cases))]
                report.append(test(comparisons,s,code,"key_"+KEY[o]))
            if code == "Nb":
                donor = load("matched")
                assert all(donor[i,"Taa"][0] == obs[j,"Taa"][0] for i,j in pairs.items())
                comparisons = [(obs[i,"Taa"],donor[i,"Taa"]) for i in pairs]
                report.append(test(comparisons,s,code,"order_action"))
            log(f"{code} seed={SEEDS[s]} completed, cumulative comparisons={sum(r['all_pairs'] for r in report)}")
    save("separability.csv",report)
    log(f"PASS {len(report)} rows. Comparisons overlap across contrasts. No pooling of error bounds.")


if __name__ == "__main__":
    main()

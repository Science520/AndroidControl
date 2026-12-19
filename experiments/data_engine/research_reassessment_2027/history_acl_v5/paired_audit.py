"""Post hoc analysis of already opened v4 cells. Reads no other evaluation split."""
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from tokenizers import Tokenizer
from check_wording import MODELS, HERE

V4 = HERE.parent / "history_acl_v4"
DATA = V4 / "private"
SEEDS = [4101, 4102, 4103]
KEY = {"a": "action", "k": "kind"}
NEEDS = {"click": {"x", "y"}, "long_press": {"x", "y"}, "type": {"text"},
         "scroll": {"direction"}, "open_app": {"app_name"}}
COLS = ["K", "K_same_type", "K_other", "K_same_type_valid", "K_last", "K_earlier",
        "K_absent", "K_same_to_Y", "K_same_to_W", "K_delta_Y", "K_delta_contract"]
OUTCOMES = ["M", "I", "wrong", "Y", "W"]


def log(s):
    print(datetime.now(timezone.utc).isoformat(timespec="seconds"), s, flush=True)


def read(path, expected=None):
    buf = path.read_bytes()
    if expected is not None:
        assert hashlib.sha256(buf).hexdigest() == expected, path.name
    return json.loads(buf)


def save(name, rows):
    with (HERE / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def unique(items):
    if len(items) != len(dict(items)):
        raise ValueError
    return dict(items)


def classify(raw, key, cap, row):
    try:
        obj = json.loads(raw, object_pairs_hook=unique)
    except (ValueError, RecursionError):
        obj = None
    other = "kind" if key == "action" else "action"
    typ = obj.get(key) if not cap and isinstance(obj, dict) and other not in obj else None
    missing = typ in NEEDS and bool(NEEDS[typ].difference(obj))
    assert row["M"] == int(missing) and row["I"] + row["Y"] + row["W"] == 1
    assert row["A"] == (typ == row["ref"])
    return typ


def check_public(code, c, s, rr):
    with (V4 / f"{code}_rates.csv").open() as f:
        rates = [r for r in csv.DictReader(f) if int(r["s"]) == s and int(r["c"]) == c]
    assert len(rates) == 10
    for r in rates:
        cell = [z[r["cell"][:-1]] for z in rr]
        assert len(cell) == int(r["n"])
        for name in OUTCOMES:
            assert sum(x[name] for x in cell) == int(r[name])


def recover(code, c, s, filename, cases, inputs, manifest, tok, ends):
    run = DATA / f"{code}{c}-1"
    name = filename.removesuffix(".metrics")
    cfg = read(run / "launch.json")["tasks"][name]
    assert (cfg["seed"], cfg["inference"], int(cfg["c"])) == (SEEDS[s], code, c)
    metrics = read(DATA / filename, manifest["metrics"][filename])
    rr = [{} for _ in cases]
    with (run / name / "outputs").open() as f:
        for line, row, (digest, i, label) in zip(f, metrics, inputs, strict=True):
            sig, token_ids, raw = json.loads(line)
            assert sig == digest and tok.decode(token_ids, skip_special_tokens=True) == raw
            assert (i, label, None) == (row["i"], row["cell"], row["donor"])
            assert label[-1] == code[-1] and label[:-1] not in rr[i]
            cap = token_ids[-1] not in ends
            assert 1 <= len(token_ids) <= 96 and (not cap or len(token_ids) == 96)
            row["type"] = classify(raw, KEY[label[2]], cap, row)
            rr[i][label[:-1]] = row
    assert all(len(z) == 10 for z in rr)
    check_public(code, c, s, rr)
    return rr


def components(pair, history):
    left, right = pair  # matching key then nonmatching key
    delta = left["M"] - right["M"]
    same = left["type"] is not None and left["type"] == right["type"]
    miss, alt = (left, right) if delta == 1 else (right, left)
    t = miss["type"]
    last = t == history[-1]
    earlier = not last and t in history
    # All contrasts use the original denominator, even when declarations change.
    return np.array([delta, delta*same, delta*(not same), delta*same*(1-alt["I"]),
                     delta*last, delta*earlier, delta*(t not in history),
                     delta*same*alt["Y"], delta*same*alt["W"],
                     left["Y"]-right["Y"], left["wrong"]-right["wrong"]], dtype=float)


def decompose(rr, histories, code, c, s, switches):
    values = np.zeros((len(rr), len(COLS)))
    for z, sign in [("T", 1), ("H", -1)]:
        for o, h in [("a", "k"), ("k", "a")]:
            pairs = [(x[z+o+o], x[z+h+o]) for x in rr]
            part = np.stack([components(p, hist) for p, hist in zip(pairs, histories, strict=True)])
            values += sign * part / 2
            for flip in [1, -1]:
                mask = part[:, 0] == flip
                n = np.rint(part[mask].sum(axis=0)*flip).astype(int)
                switches.append(dict(sample=code, c=c, seed=SEEDS[s], form=z, answer=KEY[o],
                                     missing_on="match" if flip == 1 else "different",
                                     n_pairs=len(rr), flips=n[0], same_type=n[1], same_valid=n[3],
                                     same_Y=n[7], same_W=n[8], last=n[4], earlier=n[5], absent=n[6]))
    assert np.array_equal(values[:, 0], values[:, 1]+values[:, 2])
    assert np.array_equal(values[:, 0], values[:, 4:7].sum(1))
    assert np.array_equal(values[:, 3], values[:, 7]+values[:, 8])
    return values


def summarize(array, labels, group):
    # Episode x seed x outcome. Same resampling indices across fitted policies.
    assert array.shape[1:] == (3, len(labels))
    avg = array.mean(1)*100
    n = len(avg)
    rng = np.random.default_rng(41717)
    boot = np.vstack([rng.multinomial(n, np.full(n, 1/n), 500) @ avg / n for _ in range(40)])
    lower, upper = np.quantile(boot, [.025, .975], axis=0)
    seeds = array.mean(0)*100
    return [dict(**group, n=n, measure=name, pp=avg[:, i].mean(), low=lower[i], high=upper[i],
                 **{f"s{seed}": seeds[j, i] for j, seed in enumerate(SEEDS)})
            for i, name in enumerate(labels)]


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    tok = Tokenizer.from_file(str(MODELS["3B"] / "tokenizer.json"))
    ends = set(read(MODELS["3B"] / "generation_config.json")["eos_token_id"])
    manifest = read(DATA / "complete.json")
    locks = read(V4 / "EVAL_LOCK.json")["hashes"]
    log("Read v4 manifests and local tokenizer. Using Nb, Np and Eb only.")
    switches, effects, word_change = [], [], []
    outcomes = {}
    total = 0
    for code, n in [("Nb", 562), ("Np", 562), ("Eb", 490)]:
        log(f"Checking {code} input hashes and history types")
        cohort = code[0]+".cases"
        cases = read(DATA / cohort, locks["private/"+cohort])
        assert len(cases) == n
        histories = [[a["action"] for a in x["history"]] for x in cases]
        inputs = []
        for x in read(DATA / code, locks["private/"+code]):
            assert x["sha"] == cases[x["i"]]["sha"]
            buf = json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
            inputs.append((hashlib.sha256(buf).hexdigest(), x["i"], x["cell"]))
        assert len(inputs) == n*10
        parts = []
        for c in (25, 50, 75):
            trial = []
            for s, filename in enumerate(manifest["sets"][code][str(c)]):
                rr = recover(code, c, s, filename, cases, inputs, manifest, tok, ends)
                total += len(inputs)
                trial.append(decompose(rr, histories, code, c, s, switches))
                if c == 50 and code[0] == "N":
                    outcomes[code, s] = rr
            arr = np.stack(trial, 1)
            parts.append(arr)
            with (V4 / f"{code}_effects.csv").open() as f:
                ref, = [r for r in csv.DictReader(f) if r["endpoint"] == "M" and r["metric"] == f"{c}.K"]
            assert np.isclose(100*arr[:, :, 0].mean(), float(ref["est"]), atol=1e-10, rtol=0)
            log(f"{code} c={c}, 3 seeds, cumulative rows={total}, K={100*arr[:,:,0].mean():.4f} pp")
        joint = summarize(np.concatenate(parts, axis=-1), [f"{c}.{m}" for c in (25, 50, 75) for m in COLS],
                          {"sample": code})
        effects.extend(joint)
    assert total == 145260
    log("Computing paired wording deltas on N, c=50. Positive means paraphrase minus trained.")
    cells = ["D-a", "D-k", "Haa", "Hak", "Hka", "Hkk", "Taa", "Tak", "Tka", "Tkk"]
    def vector(code):
        return np.array([[[[r[k][e] for e in OUTCOMES] for k in cells] for r in outcomes[code,s]]
                         for s in range(3)]).transpose(1,0,2,3)
    delta = vector("Np")-vector("Nb")
    labels = cells + ["D_avg", "H_avg", "T_avg"]
    allcells = np.concatenate([delta] + [delta[:,:,i:j].mean(2, keepdims=True)
                                          for i,j in [(0,2), (2,6), (6,10)]], axis=2)
    assert np.all(allcells[:,:,:,[1,3,4]].sum(-1) == 0)
    word_change = summarize(allcells.reshape(562,3,-1), [f"{k}.{e}" for k in labels for e in OUTCOMES],
                            {"sample": "Np-Nb", "c": 50})
    save("decomposition.csv", effects)
    save("switches.csv", switches)
    save("wording_delta.csv", word_change)
    log(f"PASS {total} rows. Saved {len(effects)} contrasts, {len(switches)} switch counts and {len(word_change)} wording deltas.")


if __name__ == "__main__":
    main()

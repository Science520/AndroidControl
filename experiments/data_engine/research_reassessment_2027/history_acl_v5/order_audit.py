"""Exploratory order contrast on opened Taa and Haa donor pairs at 50% coupling."""
from collections import Counter
import hashlib
import json
import numpy as np
from paired_audit import DATA, V4, NEEDS, MODELS, SEEDS, Tokenizer, read, classify, log, save


def load_rows(s, cases, manifest, locked, tok, ends, pairs):
    rows = {}
    for code in ["Nb", "matched"]:
        name = f"acl4_{code}50_1_{s}"
        run = DATA / (code+"50-1")
        assert read(run / "launch.json")["tasks"][name]["seed"] == SEEDS[s]
        path = name+".metrics"
        records = read(DATA / path, manifest["metrics"][path])
        prompts = read(DATA / code, locked["private/"+code])
        with (run / name / "outputs").open() as f:
            for line, r, x in zip(f, records, prompts, strict=True):
                i, k, d = x["i"], x["cell"], x["donor"]
                assert (r["i"], r["cell"], r["donor"]) == (i, k, d)
                if i not in pairs or k not in ("Haab","Taab"):
                    continue
                assert (d is None and code == "Nb") or (d == pairs[i] and code == "matched")
                assert cases[i]["sha"] == x["sha"]
                digest, ids, raw = json.loads(line)
                buf = json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
                assert hashlib.sha256(buf).hexdigest() == digest and tok.decode(ids) == raw
                typ = classify(raw, "action", ids[-1] not in ends, r)
                key = i, k[0], d is None
                assert key not in rows
                rows[key] = r, x["ids"], typ
    assert len(rows) == 318*4
    return rows


def trial(s, cases, history, pairs, refs, manifest, locked, tok, ends):
    rows = load_rows(s, cases, manifest, locked, tok, ends, pairs)
    changes = {}
    for i, j in pairs.items():
        a, b = history[i], history[j]
        assert sorted(a) == sorted(b) and a != b
        y = refs[i]
        is_true = a[-1] == y
        t0, t1 = (rows[i,"T",k][1] for k in (True,False))
        assert Counter(t0) == Counter(t1)
        if y not in NEEDS or is_true == (b[-1] == y):
            continue
        contrasts = []
        for z in "TH":
            (u, _, tu), (v, _, tv) = (rows[i,z,k] for k in (is_true, not is_true))
            assert u["ref"] == v["ref"] == y
            diff = u["M"] - v["M"]
            contrasts.extend([diff, u["M"]*u["A"]-v["M"]*v["A"], diff*(tu == tv == y),
                              u["A"]-v["A"], u["Y"]-v["Y"], u["W"]-v["W"]])
        changes[i] = contrasts
    log(f"Seed {SEEDS[s]} verified {len(rows)} relevant responses, {len(changes)} eligible cases")
    return changes


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    locks = read(V4 / "EVAL_LOCK.json")["hashes"]
    def checked(k):
        return read(DATA / k, locks["private/"+k])
    cases, gold = checked("N.cases"), checked("N.gold")
    pairs = {int(k):v for k,v in checked("pairs").items()}
    assert len(pairs) == 318 and all(i != j and pairs[j] == i for i,j in pairs.items())
    history = [[a["action"] for a in r["history"]] for r in cases]
    refs = [gold[r["source_id"]]["action"] for r in cases]
    manifest = read(DATA / "complete.json")
    tok = Tokenizer.from_file(str(MODELS["3B"] / "tokenizer.json"))
    ends = set(read(MODELS["3B"] / "generation_config.json")["eos_token_id"])
    log("Checked locked inputs for 159 donor blocks. Compare reference type last vs earlier.")
    values = [trial(s, cases, history, pairs, refs, manifest, locks, tok, ends) for s in range(3)]
    keys = sorted(values[0])
    assert all(sorted(a) == keys for a in values)
    labels = [f"{z}.{name}" for z in "TH" for name in ("M","M_ref","M_stable_ref","A","Y","W")]
    out = []
    for group, indices in [
        ("all", keys),
        ("true_last", [i for i in keys if history[i][-1]==refs[i]]),
        ("donor_last", [i for i in keys if history[i][-1]!=refs[i]]),
        ("click", [i for i in keys if refs[i]=="click"]),
        ("swap_only", [i for i in keys if sum(x!=y for x,y in zip(history[i],history[pairs[i]],strict=True))==2]),
    ]:
        a = np.array([[v[i] for v in values] for i in indices], dtype=float) * 100
        blocks, inv = np.unique([min(i,pairs[i]) for i in indices], return_inverse=True)
        n = len(blocks)
        totals = np.zeros((n, len(labels)))
        np.add.at(totals, inv, a.mean(1))
        counts = np.bincount(inv)
        rng = np.random.default_rng(41717)
        w = rng.multinomial(n, np.full(n,1/n), 20000)
        low, high = np.quantile(w @ totals / (w @ counts)[:,None], [.025,.975], axis=0)
        for j,name in enumerate(labels):
            out.append(dict(group=group, n=len(a), blocks=n, measure=name, pp=a[:,:,j].mean(),
                            low=low[j], high=high[j], **{f"s{seed}": a[:,s,j].mean()
                                                     for s,seed in enumerate(SEEDS)}))
        log(f"{group} n={len(a)} blocks={n} T.M={a[:,:,0].mean():.2f} T.M_ref={a[:,:,1].mean():.2f}")
    save("order.csv", out)
    log(f"PASS {len(out)} contrasts, reference mix={dict(Counter(refs[i] for i in keys))}")


if __name__ == "__main__":
    main()

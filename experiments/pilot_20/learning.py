"""Split and budget feasibility checks; this module never starts training."""
from __future__ import annotations

import random
from collections import Counter, defaultdict

SEEDS = (13, 37, 71)


def split_groups(groups, seed=13):
    """Keep episodes and exact duplicate screenshots in the same component."""
    parent = {g["group_id"]: g["group_id"] for g in groups}
    def root(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    def union(a, b):
        a, b = root(a), root(b)
        if a != b:
            parent[b] = a
    seen = {}
    for g in groups:
        for key in (("episode", g["episode_id"]), ("image", g["image_sha256"])):
            if key in seen:
                union(g["group_id"], seen[key])
            seen[key] = g["group_id"]
    components = defaultdict(list)
    for g in groups:
        components[root(g["group_id"])].append(g["group_id"])
    units = sorted(components.values(), key=lambda x: sorted(x))
    random.Random(seed).shuffle(units)
    if len(units) < 3:
        return {"status": "no_valid_three_way_holdout", "seed": seed, "independent_components": len(units),
                "train": sorted(g["group_id"] for g in groups), "validation": [], "test": [],
                "counts": {"train": len(groups), "validation": 0, "test": 0},
                "limitation": "Training smoke test only after zero-shot succeeds; no fabricated test split."}
    n_test = max(1, round(len(units)*.2))
    n_val = max(1, round(len(units)*.2))
    n_val = min(n_val, len(units)-n_test-1)
    sets = {"test": units[:n_test], "validation": units[n_test:n_test+n_val], "train": units[n_test+n_val:]}
    result = {k: sorted(gid for component in cs for gid in component) for k, cs in sets.items()}
    counts = {k: len(v) for k, v in result.items()}
    return {"status": "small_heldout_split" if min(counts["validation"], counts["test"]) < 5 else "structural_holdout_available",
            "seed": seed, "independent_components": len(units), **result, "counts": counts,
            "limitation": "Pilot splits are feasibility checks; episode count and interval width limit generalization. No hyperparameter selection on test."}


def sample_strategies(groups, n_examples, seed):
    """Unique examples; failures to match image exposure are reported, not hidden."""
    if n_examples <= 0 or n_examples % 4 or n_examples > 4*len(groups):
        raise ValueError("Shared example budget must be positive, divisible by four, and available")
    rng = random.Random(seed)
    ids = sorted(g["group_id"] for g in groups)
    all_examples = [(g, s) for g in ids for s in ("A1", "A2", "B1", "B2")]
    a = rng.sample(all_examples, n_examples)
    b = []
    for intent in ("A", "B"):
        b += rng.sample([(g, intent+j) for g in ids for j in ("1", "2")], n_examples//2)
    c_pairs = rng.sample([(g, i) for g in ids for i in ("A", "B")], n_examples//2)
    c = [(g, i+j) for g, i in c_pairs for j in ("1", "2")]
    d = [(g, s) for g in rng.sample(ids, n_examples//4) for s in ("A1", "A2", "B1", "B2")]
    arms = dict(random_individual=a, intent_balanced=b, paraphrase_preserving=c, pair_preserving=d)
    exposure = {k: dict(sorted(Counter(g for g, _ in v).items())) for k, v in arms.items()}
    return {"seed": seed, "examples_per_arm": n_examples, "arms": {k: [g+":"+s for g, s in v] for k, v in arms.items()},
            "screenshot_exposure": exposure, "screenshot_exposure_matched": all(e == exposure["pair_preserving"] for e in exposure.values()),
            "active_training_token_budget_matched": None, "training_authorized_by_this_plan": False,
            "limitation": "Do not compare unmatched plans. For unique quartet-preserving samples, exact per-image exposure forces every arm to select the same four variants on those images; a nontrivial fully matched design is unavailable in this four-variant pilot."}


def learning_plan(groups, experiment1_succeeded):
    splits = [split_groups(groups, seed) for seed in SEEDS]
    plans = []
    by_id = {g["group_id"]: g for g in groups}
    for split in splits:
        train = [by_id[gid] for gid in split["train"]]
        if train:
            plans.append(sample_strategies(train, max(4, (len(train)//2)*4), split["seed"]))
    return {"status": "requires_compute_and_verified_matching" if experiment1_succeeded else "blocked_experiment_1_not_successful",
            "training_executed": False, "base_model": "Qwen/Qwen2.5-VL-3B-Instruct (candidate; no weights loaded)",
            "seeds": list(SEEDS), "splits": splits, "sampling_diagnostics": plans,
            "required_matching": ["example_count", "nonpadding_training_tokens_measured_by_pinned_processor", "per_screenshot_exposure", "optimizer_steps", "initial_model_weight_hashes", "optimizer_configuration", "seed_count"],
            "required_controls": {"common_initialization_per_seed": True, "test_labels_used_in_training": False,
                                  "hyperparameters_selected_on": "validation only", "frozen_test_once": True,
                                  "sequence_padding_does_not_prove_active_token_matching": True},
            "next_step": "Complete human self_review and real zero-shot evaluation before training. Redesign the matched sampling experiment explicitly; do not silently relax controls."}

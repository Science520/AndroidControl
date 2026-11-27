"""Phase 4 — build a NEW Label Studio project of relational candidates for human decision.

One task = one machine-mined candidate pair (anchor record + partner record), train episodes only.
Shown: the anchor's original screenshot (clean), the same screenshot with machine-proposed boxes drawn on a COPY
(blue = window around the anchor's publisher action point, orange = where the partner's action point would land),
the partner's own screenshot, both exact source step instructions, the hypothesis, provenance, confidence and the
reason for selection. Nothing is prefilled: no predictions, no annotations, no default choices.
Existing projects are never modified (asserts new id > 10).
Usage: build_review.py            -> writes v2/R/tasks.json + images, no network
       build_review.py --import   -> creates the project and imports
"""
import collections
import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from lib import V2, Data

ROOT = Path(__file__).resolve().parents[3]
MEDIA = ROOT / "data/media/images"
TYPES = ["paraphrase", "same_state_diff_intent", "history_dependent", "instruction_conflict", "ambiguous", "same_intent_diff_state"]
TIERS = ["identical", "near_identical", "embedding_only", "different_state"]
TITLE = "ACL 2027 · AC relational candidates · 20261119"
QUOTA = [  # (bucket name, hypothesis shown to reviewer, filter, count)
    ("same_screen_different_targets", "Two DIFFERENT intents on the same screen: the alternative instruction refers to a different visible target (orange box).", 44),
    ("different_instruction_weaker_state_match", "Possibly different intents; the two screens are only embedding-similar, so the alternative target may not exist here.", 22),
    ("same_intent_paraphrase", "SAME intent, different wording: both instructions ask for the same action on this screen.", 40),
    ("history_dependent", "Same screen and (near-)same instruction inside one episode but different source actions: the correct action may depend on what happened before.", 22),
    ("instruction_conflict", "Different episodes, same screen, (near-)same instruction, different source actions: conflicting labels or two valid ways?", 16),
    ("ambiguous", "Different source actions, instruction similarity is in between: unclear whether the intents differ.", 16),
]
CONFIG = """<View>
<Header value="Machine-generated candidate. Nothing is pre-approved. Decide from the screenshots."/>
<Text name="hyp" value="$hypothesis"/>
<Header value="A. Source instruction on this screenshot (exact):"/><Text name="ia" value="$source_instruction"/>
<Header value="B. Proposed alternative instruction (exact text of the partner record):"/><Text name="ib" value="$alternative_instruction"/>
<Header value="Original screenshot (draw corrected target boxes here if needed)"/>
<Image name="image" value="$image" zoom="true"/>
<RectangleLabels name="targets" toName="image" canRotate="false"><Label value="A_target" background="#2e77cb"/><Label value="B_target" background="#d97706"/></RectangleLabels>
<Header value="Machine proposal drawn on a copy: blue = window at A's recorded action point, orange = where B's action point lands"/>
<Image name="proposal" value="$image_proposal" zoom="true"/>
<Header value="Partner record's own screenshot (where instruction B was actually given)"/>
<Image name="partner" value="$partner_image" zoom="true"/>
<Text name="prov" value="$provenance_text"/>
<Header value="1. What is the relationship between A and B on the ORIGINAL screenshot?"/>
<Choices name="relation" toName="image" choice="single" required="true">
<Choice value="different_intents_both_valid_here"/><Choice value="same_intent_paraphrase"/><Choice value="needs_history_to_decide"/>
<Choice value="conflicting_labels"/><Choice value="B_not_applicable_on_this_screen"/><Choice value="unclear"/></Choices>
<Header value="2. Is the orange box on B's intended target?"/>
<Choices name="box_b" toName="image" choice="single" required="true"><Choice value="correct"/><Choice value="wrong_i_drew_a_corrected_box"/><Choice value="target_not_on_this_screen"/><Choice value="no_single_target_(scroll/type/back/etc)"/></Choices>
<Header value="3. Is the blue box on A's intended target?"/>
<Choices name="box_a" toName="image" choice="single" required="true"><Choice value="correct"/><Choice value="wrong_i_drew_a_corrected_box"/><Choice value="no_single_target_(scroll/type/back/etc)"/></Choices>
<Header value="4. Final decision"/>
<Choices name="decision" toName="image" choice="single" required="true"><Choice value="approve_relation"/><Choice value="reject"/><Choice value="needs_second_review"/></Choices>
<Header value="Optional: corrected wording for B, and notes"/>
<TextArea name="b_corrected" toName="image" rows="2"/><TextArea name="notes" toName="image" rows="2"/>
</View>"""


def window(xy, W, H):
    cx, cy = xy[0] * W, xy[1] * H
    return [int(max(0, cx - 0.15 * W)), int(max(0, cy - 0.06 * H)), int(min(W, cx + 0.15 * W)), int(min(H, cy + 0.06 * H))]


def main():
    D = Data(); E = np.load(V2 / "C/edges.npz"); R = V2 / "R"; R.mkdir(exist_ok=True)
    q = np.load(V2 / "B/align_rank.npy")
    chk = {}
    p = V2 / "C/transplants_checked.jsonl"
    if p.exists():
        for l in open(p):
            d = json.loads(l); chk[(d["src"], d["dst"])] = d["verdict"]
    t, tier, same = E["type"], E["tier"], E["same_ep"]
    ptr = np.array([a["type"] in ("tap", "long_press") for a in D.acts])
    both_ptr = ptr[E["i"]] & ptr[E["j"]]
    filt = {
        "same_screen_different_targets": (t == 1) & (tier <= 1) & both_ptr,
        "different_instruction_weaker_state_match": (t == 1) & (tier == 2) & (same == 0) & both_ptr,
        "same_intent_paraphrase": (t == 0),
        "history_dependent": (t == 2),
        "instruction_conflict": (t == 3),
        "ambiguous": (t == 4) & (tier <= 1),
    }
    rng = np.random.default_rng(20261119); used_eps = collections.Counter(); used_screens = set(); tasks = []
    for name, hyp, count in QUOTA:
        cand = np.where(filt[name])[0]
        # strongest state evidence first, then random; spread over episodes and screens
        order = cand[np.lexsort((rng.random(len(cand)), tier[cand]))]
        got = 0
        for e in order:
            if got >= count:
                break
            i, j = int(E["i"][e]), int(E["j"][e])
            if rng.random() < 0.5:
                i, j = j, i
            ri, rj = D.rows[i], D.rows[j]
            if used_eps[ri["episode_id"]] >= 1 or used_eps[rj["episode_id"]] >= 2 or ri["screenshot"]["sha256"] in used_screens:
                continue
            assert ri["split"] == "train" and rj["split"] == "train"
            used_eps[ri["episode_id"]] += 1; used_eps[rj["episode_id"]] += 1; used_screens.add(ri["screenshot"]["sha256"]); got += 1
            W, H = ri["screenshot"]["width"], ri["screenshot"]["height"]
            box_a = window(D.acts[i]["xy"], W, H) if ptr[i] else None
            box_b = window(D.acts[j]["xy"], W, H) if ptr[j] else None
            conf = round(float(E["screen_sim"][e]) * float(q[j]), 3)
            tid = f"de2_{len(tasks):03d}"
            src_img = ROOT / ri["screenshot"]["path"]; par_img = ROOT / rj["screenshot"]["path"]
            names = {}
            for key, pth in (("image", src_img), ("partner_image", par_img)):
                dest = MEDIA / f"{tid}_{key}_{pth.name}"
                if not dest.exists():
                    os.link(pth, dest)
                names[key] = dest.name
            im = Image.open(src_img).convert("RGB"); dr = ImageDraw.Draw(im)
            if box_a: dr.rectangle(box_a, outline=(46, 119, 203), width=8)
            if box_b: dr.rectangle(box_b, outline=(217, 119, 6), width=8)
            prop = MEDIA / f"{tid}_proposal.png"; im.save(prop); names["image_proposal"] = prop.name
            reason = {"same_screen_different_targets": "identical or pixel-near-identical screens, two pointer actions at different points, clearly different instructions",
                      "different_instruction_weaker_state_match": "embedding-similar screens only (weak state evidence): tests whether visual similarity implies the target exists",
                      "same_intent_paraphrase": "equivalent source actions on matching screens with different wording",
                      "history_dependent": "same episode, matching screens, same/near-same instruction, non-equivalent source actions",
                      "instruction_conflict": "different episodes, matching screens, same/near-same instruction, non-equivalent source actions",
                      "ambiguous": "non-equivalent source actions with mid-range instruction similarity"}[name]
            tasks.append({"data": {
                "task_key": tid, "bucket": name, "hypothesis": "Hypothesis (unverified): " + hyp,
                "source_instruction": ri["step_instruction"], "alternative_instruction": rj["step_instruction"],
                "image": "/data/local-files/?d=images/" + names["image"], "image_proposal": "/data/local-files/?d=images/" + names["image_proposal"],
                "partner_image": "/data/local-files/?d=images/" + names["partner_image"],
                "image_sha256": ri["screenshot"]["sha256"], "partner_image_sha256": rj["screenshot"]["sha256"],
                "proposed_box_a_xyxy_px": box_a, "proposed_box_b_xyxy_px": box_b, "image_width": W, "image_height": H,
                "source_id": ri["source_id"], "partner_source_id": rj["source_id"], "source_action": json.dumps(ri["action"]), "partner_action": json.dumps(rj["action"]),
                "episode_goal": ri["instruction"], "partner_episode_goal": rj["instruction"],
                "state_tier": TIERS[int(tier[e])], "screen_cosine": round(float(E["screen_sim"][e]), 4), "dhash_hamming": int(E["hamming"][e]), "instruction_cosine": round(float(E["instr_sim"][e]), 4),
                "same_episode": bool(same[e]), "machine_confidence": conf, "transplant_region_check": chk.get((j, i), "not_checked"),
                "reason_for_selection": reason, "split": "train", "status": "machine_candidate_unverified",
                "provenance_text": (f"A: {ri['source_id']} action {json.dumps(ri['action'])} | B: {rj['source_id']} action {json.dumps(rj['action'])} | state match: {TIERS[int(tier[e])]} "
                                    f"(screen cosine {float(E['screen_sim'][e]):.3f}, pixel-hash distance {int(E['hamming'][e])}/256) | instruction cosine {float(E['instr_sim'][e]):.3f} | "
                                    f"{'same episode' if same[e] else 'different episodes'} | machine confidence {conf} (screen cosine x alignment percentile of B) | region check: {chk.get((j, i), 'not_checked')} | selected because: {reason}")}})
        print(name, "selected", got, "of", len(cand), "candidates", flush=True)
    (R / "tasks.json").write_text(json.dumps(tasks, indent=1, ensure_ascii=False)); (R / "label_config.xml").write_text(CONFIG)
    print("TASKS", len(tasks), "anchor episodes", len({t_["data"]["source_id"].split(":")[1] for t_ in tasks}))
    if "--import" not in sys.argv:
        return
    import requests
    base = "http://127.0.0.1:8080"; s = requests.Session(); s.trust_env = False
    s.headers["Authorization"] = "Token " + json.loads((ROOT / "experiments/remote_a100/runtime/review/state/credentials.json").read_text())["api_key"]
    def api(method, path, **kw):
        r = s.request(method, base + path, timeout=120, **kw)
        if not r.ok: print(r.text[:1500], flush=True)
        r.raise_for_status(); return r.json()
    d = api("GET", "/api/projects/", params={"page_size": 100}); projects = d["results"] if isinstance(d, dict) else d
    before = {p_["id"]: (p_["title"], p_.get("task_number")) for p_ in projects}
    assert not [p_ for p_ in projects if p_["title"] == TITLE], "project already exists"
    proj = api("POST", "/api/projects/", json={"title": TITLE, "label_config": CONFIG, "maximum_annotations": 1,
                                                 "description": "Machine-mined relational candidates from AndroidControl train episodes. Proposals only; the human reviewer makes every decision."})
    pid = proj["id"]; assert pid > 10 and pid not in before
    api("POST", "/api/storages/localfiles/", json={"project": pid, "path": str(MEDIA), "title": "data engine v2 candidates (no sync)", "synchronizable": False, "recursive_scan": False, "use_blob_urls": True, "regex_filter": "(?!)"})
    rec = api("POST", f"/api/projects/{pid}/import", json=tasks)
    x = api("GET", "/api/tasks/", params={"project": pid, "page_size": 500}); got = x.get("tasks", x.get("results", [])) if isinstance(x, dict) else x
    assert len(got) == len(tasks) and all(not t_.get("annotations") and not t_.get("predictions") for t_ in got)
    ok = 0
    for t_ in tasks:
        r = s.get(base + t_["data"]["image"], timeout=60); r.raise_for_status(); assert hashlib.sha256(r.content).hexdigest() == t_["data"]["image_sha256"]; ok += 1
    d = api("GET", "/api/projects/", params={"page_size": 100}); after = {p_["id"]: (p_["title"], p_.get("task_number")) for p_ in (d["results"] if isinstance(d, dict) else d)}
    assert all(after[k] == v for k, v in before.items()), "an existing project changed"
    (R / "import_receipt.json").write_text(json.dumps({"project_id": pid, "title": TITLE, "tasks": len(got), "annotations": 0, "predictions": 0, "served_original_screenshot_hashes_verified": ok,
                                                       "existing_projects_unchanged": before, "import": rec, "url_local": f"http://127.0.0.1:8081/projects/{pid}/data/"}, indent=1, ensure_ascii=False))
    print("IMPORTED project", pid)


if __name__ == "__main__":
    main()

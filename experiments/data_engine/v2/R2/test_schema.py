"""Schema validation for the v2 review form.
Part 1 (static): the XML has the required fields, options, single-choice + required flags, separate A/B names.
Part 2 (live round trip, in a separate 'TEST ONLY' project so the real review project gets no annotation):
  submit one synthetic annotation on the 'click on the Ok button' / 'select the pm' example choosing
  correct_but_overinclusive + overinclusive for B and drawing a tight PM rectangle, export JSON, normalise, and
  check that human fields are distinguishable from the immutable machine proposal.
"""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import migrate
from export_normalize import normalize
from make_config import DECISION, GEOMETRY, RELATION, TARGET, config

HERE = Path(__file__).resolve().parent; api = migrate.api; results = []


def check(name, cond, detail=""):
    results.append({"test": name, "passed": bool(cond), "detail": detail}); print(("PASS " if cond else "FAIL ") + name, detail, flush=True)


def static():
    root = ET.fromstring(config()); ch = {c.get("name"): c for c in root.iter("Choices")}
    exp = {"relation": RELATION, "decision": DECISION, "a_target_localization": [c for c, _ in TARGET], "b_target_localization": [c for c, _ in TARGET],
           "a_box_geometry": [c for c, _ in GEOMETRY], "b_box_geometry": [c for c, _ in GEOMETRY]}
    check("six choice fields with separate A and B names", set(ch) == set(exp), str(sorted(ch)))
    for n, opts in exp.items():
        got = [c.get("alias") or c.get("value") for c in ch[n]]
        check(f"{n}: options exactly as specified", got == opts, f"{len(got)} options")
        check(f"{n}: required single choice", ch[n].get("required") == "true" and ch[n].get("choice") == "single")
    check("target options are the 8 requested codes", [c for c, _ in TARGET] == ["correct_tight", "correct_but_overinclusive", "correct_but_underinclusive", "correct_but_contains_multiple_controls", "wrong_target", "target_not_on_this_screen", "no_single_target", "uncertain"])
    check("geometry options are the 6 requested codes", [c for c, _ in GEOMETRY] == ["tight", "slightly_loose", "overinclusive", "underinclusive", "severely_misaligned", "not_assessable"])
    rl = [r for r in root.iter("RectangleLabels")]
    check("one human rectangle control on the ORIGINAL image with separate A/B labels", len(rl) == 1 and rl[0].get("toName") == "image" and [l.get("value") for l in rl[0]] == ["A_human_corrected", "B_human_corrected"])
    imgs = {i.get("name"): i.get("value") for i in root.iter("Image")}
    check("original, proposal copy and partner screenshots are separate images", imgs == {"image": "$image", "proposal": "$image_proposal", "partner": "$partner_image"})
    check("no control draws on the machine proposal copy", all(c.get("toName") == "image" for c in list(root.iter("Choices")) + rl + list(root.iter("TextArea"))))
    check("no pre-selected choice", all(c.get("selected") is None for c in root.iter("Choice")))


def live():
    rec = json.loads((HERE / "import_receipt.json").read_text()); pid = rec["project_id"]
    tasks = json.loads((HERE / "tasks_v2.json").read_text()); ex = [t for t in tasks if t["data"]["task_key"] == "de2_000"][0]
    d = ex["data"]; check("example is the Ok / PM task", d["source_instruction"] == "click on the Ok button" and d["alternative_instruction"] == "select the pm")
    title = "TEST ONLY · AC relational v2 schema check"
    existing = [k for k, v in migrate.projects().items() if v["title"] == title]
    if existing:  # reuse the synthetic test project from an earlier run
        tid_p = int(existing[0]); x = api("GET", "/api/tasks/", params={"project": tid_p, "page_size": 10}); task = x.get("tasks", x)[0]
        W, H = d["image_width"], d["image_height"]; pm = [765, 662, 850, 722]
    else:
        tp = api("POST", "/api/projects/", json={"title": title, "label_config": config(), "description": "Synthetic schema round-trip. Not review data. Safe to delete."})
        tid_p = tp["id"]; assert tid_p != pid
        api("POST", "/api/storages/localfiles/", json={"project": tid_p, "path": str(migrate.ROOT / "data/media/images"), "title": "test", "synchronizable": False, "recursive_scan": False, "use_blob_urls": True, "regex_filter": "(?!)"})
        api("POST", f"/api/projects/{tid_p}/import", json=[{"data": {**d, "test_only": True}}])
        x = api("GET", "/api/tasks/", params={"project": tid_p, "page_size": 10}); task = x.get("tasks", x)[0]
        W, H = d["image_width"], d["image_height"]; pm = [765, 662, 850, 722]  # tight box around the 'PM' label, original pixels
        ch = lambda n, v: {"from_name": n, "to_name": "image", "type": "choices", "value": {"choices": [v]}}
        result = [ch("relation", "different_intents_both_valid_here"), ch("b_target_localization", "correct_but_overinclusive"), ch("b_box_geometry", "overinclusive"),
                  ch("a_target_localization", "correct_but_overinclusive"), ch("a_box_geometry", "overinclusive"), ch("decision", "needs_second_review"),
                  {"from_name": "human_corrected_box", "to_name": "image", "type": "rectanglelabels", "original_width": W, "original_height": H, "image_rotation": 0,
                   "value": {"x": pm[0] / W * 100, "y": pm[1] / H * 100, "width": (pm[2] - pm[0]) / W * 100, "height": (pm[3] - pm[1]) / H * 100, "rotation": 0, "rectanglelabels": ["B_human_corrected"]}},
                  {"from_name": "notes", "to_name": "image", "type": "textarea", "value": {"text": ["SYNTHETIC schema test annotation, not a human review"]}}]
        api("POST", f"/api/tasks/{task['id']}/annotations/", json={"result": result})
    exp = migrate.s.get(migrate.base + f"/api/projects/{tid_p}/export", params={"exportType": "JSON"}, timeout=120).json()
    (HERE / "validation_export.json").write_text(json.dumps(exp, indent=1, ensure_ascii=False))
    r = normalize(exp)[0]; (HERE / "validation_normalized.json").write_text(json.dumps(r, indent=1, ensure_ascii=False))
    raw = {x_["from_name"]: x_ for x_ in exp[0]["annotations"][0]["result"]}
    check("export contains all six choice fields under their own names", all(n in raw for n in ("relation", "a_target_localization", "a_box_geometry", "b_target_localization", "b_box_geometry", "decision")))
    check("B target decision exports as the code correct_but_overinclusive", r["b_target_localization"] == "correct_but_overinclusive", str(raw["b_target_localization"]["value"]))
    check("B geometry exports separately as overinclusive", r["b_box_geometry"] == "overinclusive")
    check("A and B fields are independent", r["a_target_localization"] is not None and raw["a_target_localization"] is not raw["b_target_localization"] and raw["a_target_localization"]["from_name"] != raw["b_target_localization"]["from_name"])
    hb, mb = r["human_corrected_box_b_xyxy_px"], r["machine_box_b_xyxy_px"]
    check("human corrected B box round-trips in original pixels", hb is not None and all(abs(a - b) <= 1 for a, b in zip(hb, pm)), str(hb))
    check("machine B box in export equals the original proposal", mb == [644, 560, 968, 819] == d["proposed_box_b_xyxy_px"], str(mb))
    inside = mb[0] <= hb[0] and mb[1] <= hb[1] and mb[2] >= hb[2] and mb[3] >= hb[3]; ratio = ((mb[2] - mb[0]) * (mb[3] - mb[1])) / ((hb[2] - hb[0]) * (hb[3] - hb[1]))
    check("orange box contains the tight PM box and is much larger (eligible for correct_but_overinclusive)", inside and ratio > 2, f"machine/human area ratio {ratio:.1f}")
    check("human and machine boxes live under different keys; no corrected A box was invented", r["human_corrected_box_a_xyxy_px"] is None and r["machine_box_a_xyxy_px"] == d["proposed_box_a_xyxy_px"])
    check("human box comes from the annotation result, machine box from task data", raw["human_corrected_box"]["type"] == "rectanglelabels" and exp[0]["data"]["proposed_box_b_xyxy_px"] == mb)
    check("screenshot SHA-256 and original dimensions stored", r["screenshot_sha256"] == d["image_sha256"] and (r["image_width"], r["image_height"]) == (1080, 2160) and raw["human_corrected_box"]["original_width"] == 1080)
    check("reviewer identity and timestamps stored", r["reviewer"] is not None and r["annotation_created_at"] and r["annotation_updated_at"], f"completed_by={r['reviewer']}")
    check("corrected box is not turned into a functional click region", r["functional_click_region"] == "not_assessed")
    x = api("GET", "/api/tasks/", params={"project": pid, "page_size": 500, "fields": "all"}); got = x.get("tasks", x)
    check("real v2 project still has 160 tasks, 0 annotations, 0 predictions, 0 drafts", len(got) == 160 and all(t["total_annotations"] == 0 and t["total_predictions"] == 0 and not t.get("drafts") for t in got))
    now = migrate.projects(); before = json.loads((HERE / "preservation/projects_before.json").read_text())
    check("Projects 1-11 unchanged (titles, counts, label configs)", {k: now[k] for k in before} == before)
    t198 = api("GET", "/api/tasks/", params={"project": 11, "page_size": 500, "fields": "all"}); t198 = [t for t in t198.get("tasks", t198) if t["id"] == 198][0]
    snap = [t for t in json.loads((HERE / "preservation/project11_tasks_with_drafts.json").read_text()) if t["id"] == 198][0]
    check("Project 11 draft on task 198 is intact", len(t198["drafts"]) == 1 and t198["drafts"][0]["result"] == snap["drafts"][0]["result"])
    return tid_p, task["id"]


if __name__ == "__main__":
    static(); tp, tt = live()
    ok = all(r["passed"] for r in results)
    (HERE / "schema_validation_results.json").write_text(json.dumps({"all_passed": ok, "passed": sum(r["passed"] for r in results), "total": len(results), "test_project_id": tp, "test_task_id": tt, "tests": results}, indent=1))
    print("ALL PASSED" if ok else "FAILURES", f"{sum(r['passed'] for r in results)}/{len(results)}", "test project", tp); sys.exit(0 if ok else 1)

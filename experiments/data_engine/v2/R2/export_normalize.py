"""Flatten a Label Studio JSON export of the v2 review project into one auditable record per annotation.

Machine proposals come only from immutable task data; human corrections only from annotation results. They are
stored under different keys and are never merged. A corrected box is a visual target marking: it is not, and is
not converted into, a functional click region.
Usage: export_normalize.py EXPORT.json OUT.jsonl
"""
import json
import sys

CHOICE_FIELDS = ("relation", "a_target_localization", "a_box_geometry", "b_target_localization", "b_box_geometry", "decision")
LABEL_SIDE = {"A_human_corrected": "a", "B_human_corrected": "b"}


def normalize(tasks):
    out = []
    for t in tasks:
        d = t["data"]
        for ann in t.get("annotations", []):
            rec = {
                "task_id": t["id"], "task_key": d["task_key"], "annotation_id": ann["id"], "cancelled": ann.get("was_cancelled", False),
                "reviewer": ann.get("completed_by"), "annotation_created_at": ann.get("created_at"), "annotation_updated_at": ann.get("updated_at"),
                "screenshot_sha256": d["image_sha256"], "image_width": d["image_width"], "image_height": d["image_height"],
                "source_id": d["source_id"], "partner_source_id": d["partner_source_id"],
                "machine_box_a_xyxy_px": d["proposed_box_a_xyxy_px"], "machine_box_b_xyxy_px": d["proposed_box_b_xyxy_px"],
                "machine_box_origin": "fixed window around publisher-recorded action point (immutable task data)",
                "human_corrected_box_a_xyxy_px": None, "human_corrected_box_b_xyxy_px": None, "human_box_errors": [],
                "functional_click_region": "not_assessed", "notes": None, "b_corrected_wording": None,
            }
            rec.update({f: None for f in CHOICE_FIELDS})
            for r in ann.get("result", []):
                v = r.get("value", {})
                if r["type"] == "choices" and r["from_name"] in CHOICE_FIELDS:
                    rec[r["from_name"]] = v["choices"][0] if len(v["choices"]) == 1 else v["choices"]
                elif r["type"] == "rectanglelabels" and r["from_name"] == "human_corrected_box":
                    side = LABEL_SIDE.get(v["rectanglelabels"][0])
                    W, H = r["original_width"], r["original_height"]
                    if (W, H) != (d["image_width"], d["image_height"]):
                        rec["human_box_errors"].append(f"dimension mismatch {W}x{H}"); continue
                    box = [round(v["x"] / 100 * W, 1), round(v["y"] / 100 * H, 1), round((v["x"] + v["width"]) / 100 * W, 1), round((v["y"] + v["height"]) / 100 * H, 1)]
                    key = f"human_corrected_box_{side}_xyxy_px"
                    if rec[key] is not None:
                        rec["human_box_errors"].append(f"more than one corrected box for {side.upper()}"); continue
                    rec[key] = box
                elif r["type"] == "textarea":
                    rec["notes" if r["from_name"] == "notes" else "b_corrected_wording"] = " ".join(v.get("text", []))
            out.append(rec)
    return out


if __name__ == "__main__":
    recs = normalize(json.load(open(sys.argv[1])))
    with open(sys.argv[2], "w") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(len(recs), "records")

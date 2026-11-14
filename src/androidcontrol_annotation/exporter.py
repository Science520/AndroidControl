from __future__ import annotations

import csv
import json
import shutil
import subprocess
from pathlib import Path
from collections import Counter, defaultdict
from importlib.metadata import version

from . import SCHEMA_VERSION, __version__
from .annotations import check_content, choice, content_hash, examples, multi, select_annotation, text, validate_group
from .io import IntegrityError, digest, file_hash, now, read_json, read_jsonl, unique_dir, write_json, write_jsonl
from .workflow import checkpoint, load_checkpoint, revision, user_id, verify_task


def collect(cfg, path, language="en", exclude_pilot=False):
    p, meta = load_checkpoint(cfg, path)
    # Recheck all current source artifacts and all currently known split conflicts as well.
    current = cfg.verify_manifest()
    candidates = {c["group_id"]: c for c in read_jsonl(cfg.canonical / "candidates.jsonl")}
    initial = {}
    pilot_bundle = read_json(p / "pilot_resolution.json", {})
    pilot_proofs = pilot_bundle.get("records", {})
    for project in read_json(p / "ls_initial.json"):
        for task in project["tasks"]:
            gid = task["data"]["group_id"]
            if gid in initial:
                raise IntegrityError("Same group appears in multiple initial projects")
            initial[gid] = task
    reviews = defaultdict(list)
    for project in read_json(p / "ls_reviews.json"):
        for task in project["tasks_native"]:
            gid = task["data"]["group_id"]
            if gid not in project["tasks"]:
                raise IntegrityError("Review task missing immutable local association")
            reviews[gid].append((project, task, project["tasks"][gid]))
    groups, queue, stats = [], [], Counter()
    for gid, candidate in candidates.items():
        task = initial.get(gid)
        if task:
            try:
                a = select_annotation(task)
                stats[choice(a["result"], "status")] += 1
            except ValueError:
                stats["draft" if task.get("drafts") else "unannotated_or_cancelled"] += 1
        try:
            if not task:
                raise ValueError("not_imported")
            obs = verify_task(cfg, task, candidate)
            proof = pilot_proofs.get(gid)
            if proof:
                from .pilot_review import validated_proof
                a = validated_proof(task, proof)
            else:
                a = select_annotation(task)
            if not proof and choice(a["result"], "status") != "submitted":
                raise ValueError("initial_status_" + choice(a["result"], "status"))
            if exclude_pilot and candidate["protocol_pilot"]:
                raise ValueError("pilot_excluded_from_final_test")
            if not reviews[gid]:
                raise ValueError("not_reviewed")
            project, review_task, link = max(reviews[gid], key=lambda item: (item[0]["created_at"], item[0]["project_id"]))
            verify_task(cfg, review_task, candidate, review=True)
            if project.get("pilot_session_id"):
                if digest(review_task["data"]) != link.get("review_data_hash"):
                    raise IntegrityError("Pilot review comparison data mismatch")
                if link.get("resolution_proof_hash") != (digest(proof) if proof else None):
                    raise ValueError("pilot_resolution_revision_mismatch")
            for k in ["checkpoint_id", "source_annotation_id", "source_revision_hash"]:
                if review_task["data"].get(k) != link[k]:
                    raise IntegrityError("Review task association changed: " + gid)
            initial_hash = content_hash(a["result"], task["data"]["source_binding_hash"])
            if a["id"] != link["source_annotation_id"] or initial_hash != link["source_revision_hash"]:
                raise ValueError("review_source_revision_mismatch")
            reviewed = select_annotation(review_task)
            if project.get("pilot_session_id"):
                if choice(reviewed["result"], "review_type") != "self_review":
                    raise ValueError("pilot_requires_self_review")
                if choice(reviewed["result"], "proposal_disposition") not in {"accept", "modify", "reject", "no_proposal_checked"}:
                    raise ValueError("pilot_proposal_decision_missing")
                text(reviewed["result"], "proposal_response")
            if proof and proof.get("format") == "explicit-source-versions-v1":
                from .source_reconciliation import validate_review
                validate_review(task, proof, reviewed)
            decision = choice(reviewed["result"], "review_decision")
            stats["review_" + decision] += 1
            if decision != "approved":
                raise ValueError("review_decision_" + decision)
            group = check_content(obs, candidate, reviewed["result"], language)
            final_hash = content_hash(reviewed["result"], task["data"]["source_binding_hash"])
            reviewer = user_id(reviewed)
            if user_id(a) != link["source_annotator"]:
                raise IntegrityError("Source annotator mismatch")
            group.update(revision=revision(cfg, gid, final_hash), review={
                "status": "approved", "annotator_id": user_id(a), "reviewer_id": reviewer,
                "review_type": choice(reviewed["result"], "review_type"), "review_source_revision_hash": initial_hash,
                "approved_revision_hash": final_hash, "confidence": choice(reviewed["result"], "confidence"),
                "reason_codes": multi(reviewed["result"], "reason_codes"), "notes": text(reviewed["result"], "notes", False),
                "created_at": a["created_at"], "updated_at": reviewed["updated_at"], "reviewed_at": reviewed["updated_at"],
                "source_annotation_id": a["id"], "review_annotation_id": reviewed["id"], "source_revision": link["source_revision"],
                "checkpoint_id": link["checkpoint_id"], "review_project_id": project["project_id"]})
            validate_group(group)
            groups.append(group)
        except IntegrityError:
            raise
        except (ValueError, KeyError, TypeError) as exc:
            queue.append({"group_id": gid, "queue": candidate["queue"], "reason": str(exc), "task_id": task["id"] if task else ""})
    stats.update(candidates=len(candidates), valid_groups=len(groups), approved=len(groups), expanded_instructions=len(groups) * 4,
                 different_screenshots=len({g["source"]["image_sha256"] for g in groups}), episodes=len({g["source"]["episode_id"] for g in groups}),
                 known_apps=len({g["source"]["app_or_package"] for g in groups if g["source"]["app_or_package"] != "unknown"}),
                 pilot=sum(g["lineage"]["protocol_pilot"] for g in groups), candidate_pilot=sum(c["protocol_pilot"] for c in candidates.values()),
                 conflict_candidates=sum(c["exact_train_test_conflict"] for c in candidates.values()))
    for key in ["submitted", "rejected", "needs_context", "needs_review", "draft"]:
        stats.setdefault(key, 0)
    grouping = read_jsonl(cfg.canonical / "split_grouping_manifest.jsonl")
    stats["duplicate_observations"] = sum(r["duplicate_count"] > 1 for r in grouping)
    report = {"counts": dict(stats), "issues": dict(Counter(q["reason"] for q in queue)),
              "contrast_types": dict(Counter(g["semantics"]["contrast_type"] for g in groups)),
              "languages": dict(Counter(v["language"] for g in groups for v in g["variants"])),
              "text_origins": dict(Counter(v["text_origin"] for g in groups for v in g["variants"])),
              "review_types": dict(Counter(g["review"]["review_type"] for g in groups)),
              "source_audit": {"artifacts_verified": len(current["artifacts"]), "imported_episodes": len(current["episodes"]),
                               "full_upstream_objects_verified": sum(o["full_object_verified"] for o in current["objects"]),
                               "stream_prefixes": sum(o.get("mode") == "sequential_gzip_prefix" for o in current["objects"]),
                               "duplicate_check_scope": current["coverage_note"]},
              "scientific_limit": "结构校验与复核记录不证明同义性、语义互斥或 B 分支执行成功；由人判断。",
              "selection": {"language": language, "exclude_pilot": exclude_pilot, "annotation_policy": "newest updated_at then ID; pending draft/cancel blocks; newest review project; exact source revision binding"}}
    return groups, queue, report, p, meta


def export_approved(cfg, path=None, language="en", exclude_pilot=False):
    path = path or checkpoint(cfg)
    groups, queue, report, cp, cpmeta = collect(cfg, path, language, exclude_pilot)
    test_only = cfg.values.get("test_fixture_runtime", False)
    out = unique_dir(cfg.exports_root, ("synthetic_demo-TEST-ONLY-" if test_only else "approved-") + language)
    write_jsonl(out / "annotation_groups.jsonl", groups)
    expanded = [ex for g in groups for ex in examples(g)]
    if len(expanded) != len(groups) * 4:
        raise IntegrityError("Four-member expansion invariant violated")
    write_jsonl(out / "examples.jsonl", expanded)
    with (out / "review_queue.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["group_id", "queue", "reason", "task_id"])
        w.writeheader()
        w.writerows(queue)
    write_json(out / "source_manifest.json", cfg.sources(), immutable=True)
    shutil.copy2(cfg.canonical / "split_grouping_manifest.jsonl", out / "split_grouping_manifest.jsonl")
    write_json(out / "qa_report.json", report, immutable=True)
    (out / "qa_report.md").write_text("# 标注导出 QA\n\n" + "\n".join(f"- {k}: {v}" for k, v in report["counts"].items()) + "\n\n## 问题\n\n" + "\n".join(f"- {k}: {v}" for k, v in report["issues"].items()) + "\n\n" + report["scientific_limit"] + "\n\n" + report["source_audit"]["duplicate_check_scope"] + "\n")
    (out / "dataset_card.md").write_text(("# SYNTHETIC TEST ONLY — 不可用于研究\n\n" if test_only else "") + dataset_card(len(groups), language))
    # Bundle the native snapshots and immutable fixed-checkpoint association, not an absolute-only reference.
    shutil.copytree(cp, out / "native_checkpoint")
    # Image-relative paths in examples resolve directly within the export directory.
    for g in groups:
        rel = g["source"]["image_relpath"]
        dest = out / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            shutil.copy2(cfg.data_root / rel, dest)
    package_root = Path(__file__).resolve().parent
    git = subprocess.run(["git", "rev-parse", "HEAD"], cwd=package_root, capture_output=True, text=True)
    manifest = {"created_at": now(), "schema_version": SCHEMA_VERSION, "tool_version": __version__,
                "code_version": git.stdout.strip() if git.returncode == 0 else "uncommitted_workspace",
                "code_tree_sha256": digest({str(p.relative_to(package_root)): file_hash(p) for p in sorted(package_root.rglob("*")) if p.is_file() and p.suffix in [".py", ".xml", ".json"]}),
                "dependencies": {k: version(k) for k in ["label-studio", "label-studio-sdk", "protobuf", "Pillow"]},
                "config": cfg.values, "synthetic_demo": test_only, "checkpoint_id": cpmeta["checkpoint_id"], "counts": report["counts"],
                "review_checkpoints": sorted({g["review"]["checkpoint_id"] for g in groups}),
                "files": {str(p.relative_to(out)): file_hash(p) for p in sorted(out.rglob("*")) if p.is_file()}}
    manifest["export_id"] = digest(manifest)
    write_json(out / "export_manifest.json", manifest, immutable=True)
    return {"path": str(out), "approved_groups": len(groups), "examples": len(expanded), "review_queue": len(queue)}


def dataset_card(count, language):
    return f'''# AndroidControl 同屏双意图人工增补数据

本次导出包含 {count} 个复核通过的组，指令语言 {language}，每组四条指令。
这是一份本项目新格式的单步点击指令/目标标注，不是原始 AndroidControl 格式。
来源为官方 train 的已导入观测，人工分别标注两个可见目标和各自两种同义说法。
未经裁剪或涂画的 PNG 与当前一条 variant_instruction 是唯一模型输入。
目标框、点击点、原 goal/action、树和解释均是监督目标或参考元数据。

同图只保证相同可见观测，不保证隐藏应用状态相同。B 是 manual_visible_grounding，
未经执行；原下一帧不能验证 B。结构检查及自我复核不等同于多人一致性或语义正确性证明。
pilot 用于修订规范，不应进入后续独立测试集。内部划分必须按 episode、精确图片重复关系的
传递闭包分组，并将四变体放在同一分区；family 不可靠时留空。只检查已导入部分的重复冲突。
约 80–100 组仅为可行性起点，本工具不证明研究假设，不执行训练、模型选择或模型评测。

原数据由 Wei Li, William Bishop, Alice Li, Chris Rawles, Folawiyo Campbell-Ajala,
Divya Tyamagundlu, Oriana Riva 发布，见 [AndroidControl README](https://github.com/google-research/google-research/tree/master/android_control)
及 [On the Effects of Data Scale on UI Control Agents, NeurIPS 2024](https://arxiv.org/abs/2406.03679)。
[Google Research 根说明](https://github.com/google-research/google-research/blob/master/README.md)
将数据集许可设为 CC BY 4.0、代码为 Apache 2.0。本项目为人工增补，发布者须保留原始署名、
许可及变更说明，人工文本权利另由发布者确认。对象元数据记录于 source_manifest；
不将 README 的代码版权标头解释为数据许可。截图可能有原应用内容，传播前应人工检查。
'''

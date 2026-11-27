# Input-sufficiency experiments: phase report

Updated 26 November 2026, 07:17 UTC. Nothing is running. The ECHO holder is restored and verified on all four GPUs.

## What happened since the last report

The second multi-GPU lease finished on its own at 17:57 UTC on 25 November, about an hour later than estimated and well inside its 8-hour timeout. All eight experiment jobs completed with exit code 0; none is partial, failed or missing. The lease released, the controller restored the ECHO holder, and the watchdog confirmed it. No recovery was needed and I started nothing today.

## Results actually measured

**1. Masked-input LoRA, three seeds per condition** (690 validation steps, 137 episodes; details in `final_multiseed_results.md`):

| Input | Step accuracy, mean of 3 seeds | SD across seeds | 95% interval over episodes |
|---|---|---|---|
| Screenshot only | 31.7 | 0.4 | 28.1–35.2 |
| Screenshot + goal + 3 previous actions | 62.2 | 0.5 | 58.2–66.2 |
| Screenshot + step instruction | 85.4 | 0.4 | 82.4–88.2 |

Paired gaps: +30.5 (26.1 to 35.1), +53.7 (50.2 to 57.5) and +23.2 (19.5 to 26.9). Seed variance is small; the uncertainty is almost entirely from having 137 evaluation episodes.

**2. Agreement-only control, frozen probes** (`agreement_control_report.md`): decisive selection does not beat agreement-only (−1.5 / 0.0 / −0.2 points with step instructions; −1.5 / −1.4 / −2.1 with goal + history). Agreement-only beats random by 2–4 and 7–9 points.

**3. Probe categories versus the VLM:** the screenshot-only model is 18.5 points (9.3 to 27.9) more accurate on steps the probe called screen-sufficient. The categories are only moderately stable across probe seeds (five-way kappa 0.59).

**4. Goal-only diagnostic, two seeds, exploratory:** 56.7% step accuracy. The goal accounts for about 25 of the 30 points gained by goal + history; three previous actions as text add about 6 (3.0 to 8.6).

## Status of every experiment

| Item | Status | Where |
|---|---|---|
| Agreement-only control | Completed | `agreement_control_report.md` |
| Multi-GPU lease adapter and tests | Completed | `multigpu_lease_validation.md` |
| Masked-input LoRA, seeds 1–3, three conditions (9 runs) | Completed | `final_multiseed_results.md`, `masked_input_summary.json` |
| Zero-shot baselines (3 runs) | Completed | `masked_input_lora_report.md` |
| Goal-only diagnostic (2 seeds) | Completed; exploratory, not in the original design | `final_multiseed_results.md` |
| Probe-label stability, three seeds | Completed | `audit/ladder_label_stability.json` |
| Job audit for the last lease | Completed | `job_completion_audit.json` |
| ECHO holder restoration, all six leases | Verified | `gpu_restoration_final_report.md` |
| Partially completed runs | None | – |
| Failed jobs | None. One live adapter test exits 1 by design. | – |
| Missing seeds | None for the main conditions. Goal-only has two seeds, not three. | – |
| 120-step human audit | Prepared locally; **not uploaded**, no project created | `human_audit_sampling.md` |
| Main 10% selection comparison | **Not started**; plan only | `selection_comparison_plan.md` |
| Full 190 GPU-hour matrix | Not started | – |

Not touched: test data, the sealed pilot, Label Studio and Projects 1–13, historical B1 artifacts, the seed-1 runs, the v3 controller. All checkpoints and logs are kept.

## Limitations

- **Not converged.** Validation loss was still falling by about 0.01 per 500 updates at the end. This is a matched-budget comparison at 2,000 updates on 4,000 training steps.
- **Small evaluation set.** 137 validation episodes give intervals of ±3.5–4 points. Rare actions (back, open-app, long-press) have 1–45 examples.
- **Not the official metric.** Offline single-reference matching with a 0.14 pointer tolerance; not comparable to published AndroidControl numbers.
- **One model, one dataset, one resolution cap.** Qwen2.5-VL-3B, AndroidControl, at most 448 × 28 × 28 pixels.
- **History is text only.** Previous actions, no previous screenshots.
- **Selection evidence is probe-level only.** No VLM has been trained on a selected subset.
- **Cost.** The two training leases kept the holder down for 8 h 15 min while using the GPUs at 18–28%, because training is CPU-bound under the shared quota.

## Decisions for you

1. **Paper framing.** The selection hypothesis failed and the measurement result is clean and stable. I recommend reframing around instruction dependence as a diagnostic; that needs cross-condition evaluation of the existing checkpoints and a second dataset, not more selection arms.
2. **Phase 6.** If you still want a VLM-level selection result, I recommend the reduced version: random, agreement-only, and random matched to agreement-only's action-type mix, three seeds (9 runs, about 29–36 GPU-hours, 8–9 hours of holder downtime).
3. **Human audit.** Approve or decline creating a Label Studio project for the 120 prepared steps.

I am not starting any of these without your instruction.

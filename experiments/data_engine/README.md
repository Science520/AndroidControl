# GUI data engine (A → B → C → D)

> **Current results and status: [v2/reports/REPORT.md](v2/reports/REPORT.md) (2026-11-19).** The sections below describe the first engine build and its smoke test; the v1 AndroidControl numbers are superseded by v2.

Four GPU-parallel, resumable stages over common-schema JSONL records
(`experiments/gui_factory/datasets/common_schema.json`). No human annotation is in the loop. Every machine-made
artifact keeps `provenance.annotation_channel` and is never marked human-approved.

| Stage | Module | What it produces | Cost driver |
|---|---|---|---|
| A. Screenshot representation | `engine/a_represent.py` | unique-screen embeddings, action-target crop embeddings, instruction / step-instruction embeddings (Qwen2.5-VL-3B frozen, mean-pooled) | 1 process per GPU, hash-sharded, chunk-level resume |
| B. Instruction–action alignment | `engine/b_align.py` | contrastive (screen+instruction) ↔ (crop+state-delta+action) towers; **out-of-fold** alignment score per record; joint q/k projections | seconds–minutes on 1 GPU |
| C. Counterfactual mining | `engine/c_mine.py` | typed relation edges + synthetic *transplant* records (instruction/action moved onto a near-identical screen from another episode) | blocked exact GPU kNN (fp16 matmul) |
| D. Relational utility | `engine/d_utility.py` | per-example signals (quality, difficulty, last-layer TracIn influence, contrast degree, conflict, redundancy), utility U, pair-preserving greedy selection, matched-budget probe benchmark | frozen-feature probe; minutes |

Relation types: `same_state_diff_intent`, `paraphrase`, `conflict` (cross-episode), `history_dependent` (same
episode: same screen and same instruction, different action, so the instruction is underspecified without history),
`same_intent_diff_state`.

## Run

```bash
cd experiments/data_engine
GPUS=0,1,2,3 bash run_pipeline.sh runs/<name> <records.jsonl> [...]
# optional per-stage flags: A_ARGS="--batch 64 --chunk 4096"  C_ARGS="--state-sim 0.98"  D_ARGS="--budgets 0.1 0.25"
```
Re-running the same command resumes Stage A from finished chunks. B–D are cheap and recompute.

## Smoke test (2026-11-17, local AITW pool: 478 train / 49 validation records)

End-to-end, including model loading on 4 GPUs, took about 30 s.
- B: out-of-fold alignment mean rank 0.86 (chance 0.5); 25 records flagged as misaligned (rank < 0.5).
- C: 747 same-state/different-intent, 253 paraphrase, 443 history-dependent, 35 conflict, 1,393 same-intent/different-state edges; 790 transplant candidates.
- D: the evaluation half has **20 records from 3 episodes**, so selector differences are noise. This run validates
  the plumbing only.

Diagnostic takeaway: most "same screen + same instruction, different action" pairs are inside one episode. AITW
gives the *episode goal* as the instruction at every step, which matches the B1 failure analysis. Transplanting
goal-level instructions is also unreliable (for example, "What time is it?" lands on a Chrome screen). The engine
needs **step-level instructions** (AndroidControl `step_instruction`; AMEX/CMGUI step descriptions) to make B and C
meaningful.

## AndroidControl full run (v1, finished 2026-11-17; superseded by v2)

```bash
tmux attach -t gui_engine                       # binary: /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/tmux/bin/tmux
tail -f experiments/data_engine/runs/orchestrate_androidcontrol.log
grep -c done experiments/data_engine/raw/android_control/download.log   # finished shards (of 20)
```
`orchestrate_androidcontrol.sh` downloads all 20 shards (about 50 GB, resumable, `flock`-guarded so only one
downloader runs), converts each with `adapters/androidcontrol.py` (goal and per-step instruction, PNGs deduplicated
by sha256), and keeps **train and validation only**. Official test episodes and the 40 episodes used by the earlier
annotation pilot (`reserved_pilot`) never reach a model. It then runs A→D on 4 GPUs into `runs/androidcontrol_v1/`.
Restart after a crash by rerunning the same tmux command: download, conversion and Stage A all resume.

## What has to change to make this large-scale

1. **Data, by roughly 1000×.** The local pool is 527 actions. Priority order:
   AndroidControl full (about 50 GB, 13.6k train episodes, step-level instructions and official splits), then
   AITW general remainder (about 11.5 GB listed), then AMEX (94 GB, element descriptions), then CMGUI (175 GB).
   Each needs an adapter emitting the common schema. AndroidControl should also fill `step_instruction`.
2. **Evaluation.** Use the official AndroidControl validation (137 episodes) as dev/eval, not 5 episodes.
3. **Order of experiments.** First screen selectors with the Stage-D probe at matched budgets and 3 seeds.
   Only promote a selector to Qwen LoRA once it beats random on the probe with non-overlapping seed spread.
4. **Stage A throughput** at 448×28×28 max pixels still needs measuring on a real shard. Treat the 1M-screens-per-few-hours figure as an estimate.

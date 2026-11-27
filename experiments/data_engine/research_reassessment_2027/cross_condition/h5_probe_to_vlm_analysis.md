# H5: does the frozen-feature probe predict the fine-tuned VLM's sensitivity?

**Short answer: weakly, and not in the way the hypothesis needs. H5 should not anchor the paper.** The probe predicts which steps are hard for the VLM a little better than chance. It barely predicts which steps are sensitive to removing an input, and two of its four specific predictions fail outright. Knowing the action type predicts the VLM's sensitivity far better than the probe does.

Numbers: `supplement_results.json` (`h5_probe_to_vlm`); category means in `cross_condition_results.json` (`probe_cells`). Figure: `cross_condition_visualizations/5_probe_category_sensitivity.png`.

## Setup

- **Steps:** the 600 probe-labelled steps. Each is from a different training episode, so steps are independent episodes here. None of those episodes was used to train any LoRA checkpoint.
- **Probe side:** out-of-fold correctness of four small probes on frozen embeddings (screen; + goal; + goal + history; + step instruction), averaged over three probe seeds. The probe never trained on the episode it scores.
- **VLM side:** per-step correctness of the fine-tuned checkpoints under each input, averaged over three seeds, and the within-checkpoint drops.
- **Measures:** Pearson correlation between probe score and VLM outcome; the same after removing action-type means from both ("partial"); AUC for the VLM outcome holding in at least two of three seeds; variance explained. Intervals: bootstrap over the 600 steps.
- **Reweighting:** the 600 steps are 120 per probe category. All headline numbers are reweighted to the natural category shares of the training set (24% / 11% / 13% / 22% / 29%). The unweighted values are in the JSON and differ little.

## Does the probe predict whether the VLM gets a step right?

| Probe score | VLM outcome | r (95% interval) | Partial r given action type | AUC |
|---|---|---|---|---|
| Screen-only probe right | A right (screenshot-only VLM) | 0.25 (0.16 to 0.34) | 0.32 (0.24 to 0.41) | 0.62 |
| Goal + history probe right | B right | 0.31 (0.24 to 0.38) | 0.31 (0.24 to 0.37) | 0.66 |
| Step-instruction probe right | C right | 0.31 (0.23 to 0.39) | 0.26 (0.18 to 0.34) | 0.70 |

Real but modest. When the screen-only probe is right in all three seeds, model A is right 51% of the time; when it is wrong in all three, 27%.

## Does the probe predict sensitivity to removing an input?

This is what H5 asks. Each row pairs a VLM sensitivity with the probe quantity that should predict it.

| Probe quantity | VLM sensitivity (same checkpoint) | r (95% interval) | Partial r given action type | AUC |
|---|---|---|---|---|
| Probe gain from the instruction | C's loss when the instruction is removed | 0.23 (0.16 to 0.29) | 0.16 (0.08 to 0.23) | 0.64 |
| Screen-only probe right ("screen-sufficient") | C's loss when the instruction is removed | **0.04 (−0.05 to 0.12)** | 0.02 (−0.08 to 0.10) | 0.51 |
| Probe gain from goal + history | B's loss when goal and history are removed | 0.14 (0.06 to 0.21) | 0.11 (0.03 to 0.18) | 0.55 |
| Probe gain from history | B's loss when history is removed | **0.03 (−0.04 to 0.12)** | 0.05 (−0.04 to 0.13) | 0.52 |
| Probe gap between instruction and goal + history | C's loss when the instruction is replaced by goal + history | 0.31 (0.23 to 0.38) | 0.23 (0.14 to 0.31) | 0.66 |

- **"Screen-sufficient" does not mean the VLM can do without the instruction.** Model C loses 76 points on steps the probe called screen-sufficient and 76 on the rest (difference 0.1, −8.5 to 8.5). The category that motivated the whole profile has no relation to the fine-tuned model's dependence.
- **"Needs history" does not predict B's history sensitivity.** B loses 29.7 points on those steps and 23.7 on the rest (difference 6.0, −2.4 to 14.8).
- **One prediction holds.** Steps the probe says need a step instruction and cannot be solved from goal + history are where model C suffers most when given goal + history instead: a 71-point loss against 46 elsewhere (difference 25.7, 16.6 to 34.8).
- Part of the association in the first row is not about sensitivity at all. Model C loses nearly everything it gets right, so "loss when the instruction is removed" is close to "C was right", which is the difficulty signal again.

## How much does the probe add to knowing the action type?

Share of variance in the VLM outcome explained (natural weighting):

| VLM outcome | Action type alone | Probe alone | Both | Added by the probe |
|---|---|---|---|---|
| C's loss when the instruction is removed | 0.359 | 0.053 | 0.375 | 0.016 |
| B's loss when goal and history are removed | 0.083 | 0.019 | 0.094 | 0.011 |
| B's loss when history is removed | 0.049 | 0.001 | 0.051 | 0.002 |
| C's loss when the instruction is replaced | 0.195 | 0.095 | 0.237 | 0.042 |
| A right | 0.084 | 0.063 | 0.178 | 0.094 |
| B right | 0.022 | 0.095 | 0.114 | 0.092 |
| C right | 0.058 | 0.097 | 0.123 | 0.065 |

For sensitivities the probe adds 0.2 to 4 points of variance on top of a seven-way action label that costs nothing. For plain correctness it adds 7 to 9 points.

## Is the weakness just noise?

Partly, and not enough to matter. One VLM seed predicts another seed's per-step outcome with r = 0.70 to 0.86. One probe seed predicts another with r = 0.29 to 0.71; the history-gain score is the least stable (0.29). Correcting the correlations above for seed noise on both sides raises the largest from 0.31 to about 0.38 and leaves the two null results null (0.01 and 0.08). The ceiling set by the VLM's own reproducibility is far above what the probe reaches.

## What this supports

- Supported: a cheap frozen-feature probe carries a modest per-step signal about which steps a fine-tuned VLM will get right, beyond action type.
- Supported in one case: it flags steps where goal + history cannot stand in for a step instruction.
- Not supported: that probe "sufficiency" categories describe what a fine-tuned model depends on. Removal sensitivity is governed by action type and by what the model was trained on, not by the category.

This fits the earlier agreement-control result: the probe labels mostly measure difficulty, not information dependence.

## Limits

- 600 steps, one dataset, one backbone, one probe design (a small MLP on Qwen2.5-VL-3B embeddings). A stronger probe might do better; this one does not.
- Only the marker removals and the goal + history substitution were run on the probe-labelled set. The field-deleted variants and the goal-only substitution were run on validation only, where no per-step probe outputs exist, so H5 is untested for them.
- The probe was trained on steps from the same pool the LoRA training subset was drawn from, though never on the scored episodes.
- Compared with OmniGUI, the closest prior analogue, this is a different test: learned labels instead of human ones, a fine-tuned model instead of zero-shot ones.

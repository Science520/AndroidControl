# Wrong-instruction control: feasibility report

**Nothing in this file has been run on a GPU.** The donor pairing was built and audited on CPU (`wrong_instruction/build_pairing.py`, `wrong_instruction/pairing_audit.json`). The experiment waits for your review.

## Is it needed?

Yes, for one specific claim: that the models follow what the instruction *says*, not merely that they behave differently when instruction-like text is present.

What the finished experiment already shows:

- Content matters. In model C's instruction slot, `none` gives 11.2%, the episode goal gives 36.5%, the true step instruction gives 85.4%.
- Text alone drives most non-pointing actions. With the wrong screenshot, model C still gets scroll 86%, open_app 90%, back 100%.

What it does not show: what happens when the text and the screen disagree. In every finished cell the text is either absent or consistent with the task. Two readings remain open for the surprising result that the screenshot-only model reaches 75% when handed an instruction:

1. It reads the instruction and does what it says.
2. The instruction mostly tells it which kind of action is wanted, and the screen does the rest.

A wrong instruction separates them. Under reading 1 the model follows the wrong text: accuracy against the true action collapses and the output matches the donor's action. Under reading 2 accuracy survives. Agent-ScanKit's instruction-substitution probe is the published version of this test and found both behaviours across public agents, so reviewers will expect it.

It is not needed for the removal and substitution results, which stand without it.

## Design

**Intervention.** The step's own screenshot and the checkpoint's own prompt layout, with the text taken from a step in a different episode. Nothing else changes: same system prompt, pixels, decoding and parser as the finished run (`cross_eval.py`, one new option). History, where present, stays the recipient's own and causal.

**Two donor pairings, both deterministic (fixed hash order, no random seed):**

| | Random | Mismatched |
|---|---|---|
| Rule | first step in hash order from another episode whose text differs | same, and the donor's true action has a different type, and the two texts share no content word |
| Donor from the same episode | 0 of 690 | 0 of 690 |
| Donor text identical to the recipient's | 0 | 0 |
| Donor from an episode with the same goal | 0 | 0 |
| Donor's true action has the same type as the recipient's | 266 | 0 |
| Donor's true action identical to the recipient's (following the wrong text would be scored correct) | 8 | 0 |
| Texts sharing a content word | 33 | 0 |
| Recipient's typed text or app name present in the donor text | 0 | 0 |
| Distinct donors used | 686 | 414 (one donor used at most 12 times) |

These are for step-instruction donors; goal donors are audited the same way in the JSON (16 identical-action pairs under random, 0 under mismatched).

Why both: the random pairing is the unbiased one, but in 266 pairs the donor is also, say, a click, so a model that only takes the action type from the text would look as if it ignored the swap. The mismatched pairing removes that ambiguity at the cost of re-using donors. The 8 random pairs whose donor action equals the recipient's are reported separately and excluded from the "followed the wrong text" rate.

**Ground truth.** The recipient's target is the scoring reference and is never shown. The donor's target is used for scoring only, to ask whether the model did what the wrong text says. Neither target enters any prompt; the prompt builder receives only the donor's text field.

**Outcomes, reported separately from the missing-instruction results:**

1. Accuracy against the true action (does the wrong text destroy performance?).
2. Rate of following the wrong text: predicted type equals the donor's type; and for scroll, type, open_app, back and wait, the full donor action. Clicks are scored on type only, since the donor's coordinates belong to another screen.
3. Rate of matching the model's own no-instruction prediction (is the text being ignored?).
4. All three by action type, by pairing, and on originally-correct steps.

**Cells.**

| Model | Text replaced | Pairings | Seeds | Cells |
|---|---|---|---|---|
| C (trained on step instructions) | step instruction | random, mismatched | 3 | 6 |
| A (never trained on them; OOD) | step instruction | random, mismatched | 3 | 6 |
| B (trained on goal + history) | goal, own history kept | random, mismatched | 3 | 6 |
| B (OOD) | step instruction | random | 3 | 3 |

21 cells × 690 validation steps = 14,490 generations. No probe-labelled set, no training, no test data.

## Compute, from measured throughput

Measured in the finished run (42,390 generations, 30 jobs, four GPUs):

| Quantity | Value |
|---|---|
| `generate()` per example | 0.90 s |
| In-cell wall time per example (with preprocessing) | 1.04 s |
| GPU-seconds per example including model loading | 1.07 |
| Lease wall time per example on four GPUs | 0.285 s (12,071 s from holder suspension to verified restoration) |

| Version | Generations | GPU-hours | Holder downtime on four GPUs |
|---|---|---|---|
| Full design (21 cells) | 14,490 | 4.3 | about 69 minutes |
| Minimum (models C and A only, 12 cells) | 8,280 | 2.5 | about 39 minutes |

GPU utilisation would again be 20–35%, since generation is limited by CPU.

## Recommendation

Run the full design. The B rows cost 30 extra minutes and answer whether a goal is followed the same way as a step instruction. The pairing files are fixed now, before any output exists, so the protocol is already frozen.

## Risks

- The mismatched rule uses action type and word overlap as a stand-in for "semantically incompatible". A wrong instruction can still be executable on the recipient's screen by coincidence (for example "scroll down" works on most screens). That is why following the wrong text is scored against the donor's action instead of being inferred from lost accuracy.
- Donor re-use under the mismatched pairing (up to 12 times) correlates errors across steps; intervals must resample episodes.
- If the models turn out to follow wrong text almost always, the result mostly restates the wrong-screenshot control. It would still close the alternative reading for the paper.

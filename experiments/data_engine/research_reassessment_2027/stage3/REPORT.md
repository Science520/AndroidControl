# Stage 3 report: source audit, format-shift control, and the proposed training runs

28 November 2026, 08:33 UTC. Nothing is running. The ECHO holder is restored and verified on all four GPUs. **No training has been launched;** the design and cost are below for your approval.

## Where the execution order stands

| Step in your directive | Status |
|---|---|
| 1. Source-level novelty verification | Done (`source_level_verification.md`) |
| 2. Format-shift control | Done (`format_shift_protocol.md`, `format_shift_results.md`) |
| 3. 50% dose-response, three seeds | **Prepared, waiting for approval** |
| 4. Standard low-level context condition | **Prepared, waiting for approval** |
| 5. Reassess H1–H4 | Done with current evidence (`hypothesis_reassessment.md`); to be redone after steps 3–4 |
| 6. Is GUIOdyssey matched training necessary? | Answered: justified, after steps 3–4 |
| 7. Second-dataset experiment | Not started |
| 8. ACL proposal and schedule | Interim schedule below; full update after steps 3–4 |

## Decision needed

**Approve or decline the two training conditions:** mix50 (step instruction shown in half of the training examples) and lowlevel (goal + history + step instruction), three seeds each.

- Cost: 19–27 GPU-hours; one lease of about 6–8 hours on four GPUs, after a 5-minute smoke lease. The holder is down for that time.
- Everything else matches the nine existing runs, including the same 4,000 training steps in the same order.
- Full design, pre-registered outcomes and what would count as support or refutation: `training_experiments_design.md`.

I recommend approving both. Without them, H1 rests on two training conditions and the "learned" part of H2 cannot be separated further.

One smaller item for you: after today's long lease the controller's own holder check timed out before the holder had warmed up, and the watchdog completed the verification (`GPU_restoration_report.md`). Lengthening that check window would be a change to the validated controller. I have not made it.

## What was done today

1. **Read ten papers at the source,** fetched directly from arXiv without a proxy. The earlier audit's claims hold for all ten. Three statements in our own files were wrong and are listed in the verification file. One finding weakens our position: the Information Abundance Paradox already runs a dose-response on training-context informativeness (in text question answering), so ours would transfer that design to an agent.
2. **Ran the format-shift control** on the six existing B and C checkpoints: 18 cells, 12,420 generations, all gates passed. It cost 6.3 GPU-hours of lease against a target of about 3 (slower generation under CPU contention, and two GPUs idle near the end because of my job layout).
3. **Measured how much each text field determines the action,** on CPU, for AndroidControl and GUIOdyssey.
4. **Prepared the training experiments** (code, data files, lease specifications, 7,590 evaluation prompts checked on CPU). Nothing launched.

## The eight questions

**1. Does context determinacy predict dependency?** Not established. The step instruction determines the action far more than goal + history does (81% against 42% of non-click action types from the text alone), and only the step-instruction model shows a deficit when its text is missing (−15.0 against the screenshot-only model; goal + history −1.1). That is two conditions. Across action types the simple form fails: the instruction determines clicks, scrolls, typing and app-opening about equally, but the deficit is confined to clicks (−19.0) and scrolls (−52.3), the actions a screenshot-only model can partly do. This is exploratory.

**2. Can the missing-information effect be separated from prompt-format shift?** Yes, for the three layout changes tested. With content intact, renaming, reordering or relabelling a field costs the step-instruction model 0.0–0.4 points and the goal + history model 0.1–3.1. Removing the content costs 74.2 and 35.5. What remains unseparated is "field absent" versus "information absent", which no inference-only test can split.

**3. Does instruction exposure causally change conflict-handling behaviour?** Yes at the two endpoints, which differ only in training input. Given a wrong click instruction, the model trained on instructions answers "wait" 73% of the time and the model that never saw one 10%; it also follows a wrong scroll direction 94% against 63%. Whether this scales with exposure, and whether it holds when a correct goal is in the same prompt, is untested.

**4. Can context substitutability be predicted from information redundancy?** Exploratory support only. For the step-instruction model, the goal restores 75% of native accuracy on typing and 63% on app-opening, where the goal contains the typed text or app name in about 90% of steps; it restores 26% on clicks and 8% on scrolls. I picked that redundancy measure after seeing the result. GUIOdyssey offers a clean test, because only 40% of its typing steps have the typed text in the goal.

**5. What is new compared with GUIOdyssey and Agent-ScanKit?** Neither controls training. GUIOdyssey trains on high-level, low-level or both and reports a 2 × 3 table of aggregate scores; it has no screenshot-only model, no format control and no wrong instructions, and its step instructions were generated from the true action. Agent-ScanKit removes and substitutes instructions on 18 public agents and reads the result as a change in accuracy. What ours adds:
   - a screenshot-only reference that splits the loss into what no model could know and what fine-tuning cost;
   - a format control showing the loss is not a layout effect;
   - a record of what the model did with a wrong instruction, not only whether it was right;
   - a text audit that says, before training, where substitution should work.

   None of this is a first observation of context dependency or of train–test asymmetry.

**6. Which results support an ACL-level contribution?** Today, three results are solid: the conditional deficit (−15.0 against −1.1), the format-shift null, and the wrong-instruction behaviours. They are a careful controlled measurement on one 3B model and one dataset with 690 evaluation steps, of phenomena already reported in general form. I do not think that is enough for the main conference as it stands. It becomes a credible submission if (a) mix50 and lowlevel show the dependency can be predicted or controlled by training design, and (b) the GUIOdyssey predictions hold.

**7. Which hypotheses failed?**
   - Decisive data selection beating agreement-only selection (phase 2).
   - The frozen-feature probe predicting VLM context sensitivity (H5), kept as a negative result.
   - Our original novelty claim that instruction removal had not been measured in GUI agents.
   - The simple form of H1 across action types (exploratory, above).
   - The pre-registered "negligible" threshold for the goal + history model: its reorder interval reaches 5.4, above the 5-point limit.

**8. What is the minimum remaining experiment set?**

| Experiment | Purpose | GPU-hours | Status |
|---|---|---|---|
| mix50 and lowlevel on AndroidControl, three seeds each | H1 beyond two conditions; H3 under partial exposure and mixed context; whether C is an unusual setup | 19–27 | prepared, needs approval |
| GUIOdyssey: screenshot-only, goal + history, step instruction; three seeds; cross-condition and wrong-instruction evaluation | second dataset; pre-registered tests G1–G3 | 30–46 | data ready, design drafted, not launched |
| mix25 and mix75 | only if mix50 lands between the endpoints | 19–27 | files built, not proposed |

A second backbone would strengthen H3 but needs a model download, which is not authorised and not in this minimum.

## GUIOdyssey: is matched training necessary?

Yes, with conditions; details and the three predictions fixed in advance are in `hypothesis_reassessment.md`. It is not a replication of their Table 8 if it includes a screenshot-only model, wrong instructions, and the typing-step split (48 development typing steps with the typed text in the goal, 66 without). It should follow mix50 and lowlevel, because their outcome decides whether a mixed condition belongs in the design. I have not launched it. No sealed episode or screenshot was touched, and nothing was downloaded.

## Interim schedule to the 4 January deadline

| Dates | Work | Depends on |
|---|---|---|
| 28–29 Nov | mix50 and lowlevel: smoke, one training lease, analysis; H1–H4 reassessed | your approval |
| 30 Nov–3 Dec | GUIOdyssey matched training and evaluation, protocol frozen first | your approval after seeing the step above |
| 4–6 Dec | mix25 and mix75 if justified; otherwise robustness checks on existing checkpoints | mix50 result |
| 7–20 Dec | Draft: framing as a controlled decomposition, related work stated accurately | – |
| 21 Dec–3 Jan | Internal review, figures, limitations, final checks | – |

If mix50 shows no change from C and the GUIOdyssey predictions fail, I would recommend a Findings or workshop target with the measurement as the contribution, and I will say so then.

## Download policy

Recorded as a standing rule. Today's only network access was ten arXiv pages, fetched directly with the proxy variables unset. Direct access from this server works for arxiv.org and github.com and fails for huggingface.co, aclanthology.org and openaccess.thecvf.com. If a future download needs one of those, I will report the error and wait.

## Files in `stage3/`

| File | Content |
|---|---|
| `source_level_verification.md` | ten papers as read; corrections to our files |
| `format_shift_protocol.md`, `format_shift_results.md` | protocol frozen before the run; results |
| `format_shift/runs/fs_20261128a/` | predictions, results, checks, manifest (read-only) |
| `determinacy_audit.py/.json` | text-only determinacy of each field, both datasets |
| `h1_h4_exploratory.py/.json` | per-action analysis for H1 and H4 |
| `hypothesis_reassessment.md` | H1–H4 status; GUIOdyssey predictions and decision |
| `training_experiments_design.md` | mix50 and lowlevel: design, pre-registration, cost |
| `dose_response/` | prepared code, data and lease specifications; nothing run |
| `GPU_restoration_report.md` | both leases, holder verification, the one anomaly |

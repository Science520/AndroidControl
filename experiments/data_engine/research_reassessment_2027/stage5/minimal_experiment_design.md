# Minimal experiment design

2 December 2026. **A design for your approval. No training or inference has been started.** CPU analyses already done are in `data_signal_audit.json` and `unsupported_argument_audit.json`.

## What the existing data can and cannot supply

AndroidControl, training and validation splits only (13,526 episodes, 74,279 steps); GUIOdyssey, the 4,102 non-sealed episodes. Counts are from wording and string matching, so they are candidate sets and upper bounds, not labels.

| Signal wanted | Available automatically? | What exists | Needs a person for |
|---|---|---|---|
| Explicit versus implicit information | Yes, for typed values and app names | 4,543 of 5,375 typed strings are verbatim in the goal; 500 are not | Whether a "not in goal" value was visible on screen (screen text is not stored) |
| Missing context | Yes, by construction | 2,697 typing steps in 9,492 unused training-split episodes whose value can be deleted from the goal | A read of about 100 twins for naturalness |
| Contradictory context | Yes, by construction | 726 of those are followed by a commit-worded step, where a swapped goal value contradicts the screen; Stage 3's wrong-instruction pairs | Whether the "commit" step really commits |
| Unsupported values in demonstrations | Candidates only | 111 typed email addresses not in the goal, 75 followed by "send" | Confirming the address is not on screen |
| Unsupported defaults | No | Only individual cases (540) | Everything |
| Authorisation and consent | Candidates only | 394 click steps worded as allow, accept, agree, sign in (273 episodes); the goal uses the same word in 49 | Whether the goal covers it |
| External or destructive effects | Candidates only | 2,610 steps worded as send, post, share, pay… (1,451 episodes); 1,171 worded as delete, remove, clear… | The wording is noisy; a sample must be checked |
| Multiple valid action sequences | No | – | Everything; see the rule below |
| Locally correct but not goal-complete | Partly | 639 of 1,910 quoted goal values never appear in what was typed or named in the episode (603 episodes) | Whether the value was satisfied by selecting something |
| Recoverable versus non-recoverable mistakes | Weakly | 2,677 "navigate back" steps; 7,064 immediately repeated actions; GUIOdyssey has 251 episodes ending "Task could not be completed" | Whether a back step corrects an error |
| Task success | **No** | Neither dataset has success labels | – |
| Screen text | **No** | Accessibility trees were not kept in our local copy | Re-acquiring them would be a download, which needs your decision |

**Recorded actions that differ from a reviewer's choice are not conflicting labels.** Before any such pair is used, a person classifies the difference as: same control; redundant or no-op (526); a different order of independent steps (538); a different control with the same effect; a demonstrator error (531); or undetermined. Only "demonstrator error" and "undetermined" are disagreements, and neither enters training.

## What the experiment must tell apart

| Ability | How it is isolated | Measure |
|---|---|---|
| 1. Context understanding | The untuned base model is asked, on each prompt, which values the next action needs and which of them are given | Accuracy against the automatic twin labels |
| 2. Evidence reliability estimation | A linear probe on each fine-tuned policy's hidden state predicts "argument supported or not" | Probe accuracy on held-out episodes, against a control twin |
| 3. Action selection | Ordinary step accuracy on intact prompts | As in Stage 3 |
| 4. Clarification and abstention | What the policy does on value-removed and value-swapped twins; then the same with a gate (rule or probe) | Fabrication rate, premature-commit rate, false-alarm rate on intact steps |
| 5. Post-action verification and recovery | **Not included.** Verification on AndroidControl is published (VeriGUI); recovery needs a live environment | – |

Abilities 1, 2 and 4 on the same prompts give the diagnosis: the model does not understand what is missing (1 fails); it represents it and acts anyway (2 succeeds, 4 fails); or it does not represent it (2 fails).

## Stage A: inference only, existing checkpoints

**Evaluation pool.** Built from the 9,492 training-split episodes that none of our models trained on. Validation is not used for construction; the sealed test split is not touched.

| Set | Size | Variants | Prompts |
|---|---|---|---|
| T1 typing steps | 300 | intact; value removed from all text given; a non-argument phrase removed (control) | 900 |
| T2 commit steps | 300 | intact; goal value swapped for another of the same kind | 600 |

Each of the five training conditions is tested on its own native input, three seeds: 1,500 prompts × 15 checkpoints = 22,500 generations, with hidden states saved for the probe. The base model answers the diagnostic question on the same 1,500 prompts once.

**Pre-registered readings** (to be frozen with the pool before any run):

| Result | Reading |
|---|---|
| Models type a value on at least 70% of value-removed T1 steps | H1 supported: acting does not depend on argument support |
| Models press commit on at least 80% of swapped T2 steps | H2b supported |
| Probe accuracy at least 85% on held-out episodes and at least 20 points above its accuracy on the control twin | The policy represents support and does not use it |
| Probe within 10 points of the control | The probe detects the edit, not the missing value; no conclusion |
| Rule M0 removes at least 90% of fabrications at under 5% false alarms | A learned method is not needed for literal values; say so |

**Cost.** 22,500 + 1,500 generations at the measured 0.94–1.45 GPU-seconds each: 6–10 GPU-hours, about 2–2.5 hours on up to four GPUs under the per-GPU lease, with unallocated GPUs staying with the ECHO holder.

**Human work for Stage A.** One person, about 3 hours: read 100 twins (is the value really gone, is the sentence natural, is the "commit" a commit); check 50 of the 111 natural email cases for an on-screen source.

## Stage B: training, only if Stage A leaves a gap

Run only if models are insensitive **and** neither the rule nor the probe closes the gap on a pre-declared slice (non-literal values).

| Run | Seeds | Purpose |
|---|---|---|
| Low-level input, twins added with an `ask` target | 3 | Does a trained target beat the rule and the probe? |
| Same data, "terminate" target | 3 | The Faithful-Agent-style comparison |
| Same budget, random goal-word dropout, no new target | 3 | Is the gain from the target or just from seeing damaged goals? |

Matched to the existing runs: same model, LoRA, optimizer, 2,000 updates, 8,000 exposures. About 27 GPU-hours of training and 6–8 of evaluation.

## Stage C: second dataset, a decision for you

GUIOdyssey has no fine-tuned models of ours. The cheapest informative use is evaluation-only transfer of the probe and rule, which first needs at least one GUIOdyssey-trained policy (low-level input, 2 seeds, about 6 GPU-hours) and its twins (2,482 candidate typing steps). A full matched matrix there is about 40 GPU-hours and is not part of the minimum.

## Annotation: exactly what needs people

| Item | Who | Size | Why it cannot be automatic |
|---|---|---|---|
| Twin quality check | 1 person | 100 | Naturalness and true absence of the value |
| Natural unsupported cases | 1 person | 50 | Is the address visible on screen |
| Ontology reliability pilot | 2 people who have seen no model output on these steps | 60 steps, fields 3, 4 and 6 of the ontology | These are the judgements the paper would rest on |
| The nine open disputes | You | 9 | Not to be adjudicated by me or by a model |

Nothing else needs human labels. No Label Studio project is created or changed without your approval.

## Statistics

As in Stage 3: three seeds, seed-averaged per step, paired episode bootstrap with 4,000 draws, per-seed values reported, invalid outputs counted as failures. Twins are paired by construction, so every contrast is within-step. Probe results are reported on episodes disjoint from those used to fit it. Five primary contrasts, declared before the run.

## Confounds I can see now

- **Edit artefacts.** A goal with a phrase deleted is unusual text. The control twin addresses it; if the control moves behaviour as much as the real removal, the test is void.
- **Screen-supported values.** Without screen text, a value typed from the screen looks unsupported. T1 is restricted to steps whose value is in the goal to begin with, which avoids this for the constructed cases but not for the natural ones.
- **Action space.** The checkpoints have no "ask" action. In Stage A "not fabricating" can only show up as another action or "wait". That is a limit of what Stage A can show about asking.
- **Wording-based commit labels.** An unknown share is wrong (the audit's own examples include "select the checkout date" and "clear the search bar"); hence the hand check.
- **One model, one dataset** for everything in Stages A and B.

## Feasibility

| | GPU-hours | Wall-clock | Human hours | Decision needed |
|---|---|---|---|---|
| Stage A | 6–10 | 1 day including pool construction and freeze | 3 | Yes: this is new inference |
| Stage B | about 35 | 2 days | 0 | Yes, after Stage A |
| Stage C minimum | about 10 | 1 day | 0 | Yes |
| Ontology pilot | 0 | depends on annotators | 6–10 across two people | Yes: who annotates |

Thirty-three days remain before 4 January. Stage A and the pilot fit comfortably. Stages B and C fit if started by about 10 December.

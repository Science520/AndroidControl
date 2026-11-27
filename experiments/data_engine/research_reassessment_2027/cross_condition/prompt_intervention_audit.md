# Prompt intervention audit

How information is removed or replaced without changing anything else. Definitions: `interventions.py`. Evaluation loop: `cross_eval.py`.

## What is held fixed

| Component | Training-time evaluation | Cross-condition evaluation |
|---|---|---|
| System prompt | fixed text, hash `687350b6…` | same object, imported; hash asserted against each run's config |
| Message structure | system, then user = [image, text] | same |
| Image | the step's screenshot, RGB | same file (except the image-swap control) |
| Pixel limits | 64 × 28 × 28 to 448 × 28 × 28 | read from the run's config and asserted |
| Chat template | processor's, with generation prompt | same call |
| Decoding | greedy, 96 new tokens, batch 1, cache on | same |
| Precision, attention | bfloat16, sdpa | same |
| Output format | one JSON action | same; same strict parser |
| Coordinates | normalised 0–1 in the target; no conversion at inference | same; scorer imported unchanged |
| Target | `target` field of the row | same field, never passed to a prompt builder |

The one unavoidable difference is how the weights get into memory: the stored predictions came from the model at the end of training, the new ones from the saved adapter loaded into a fresh base model. The smoke test showed the outputs are identical (1,080 of 1,080).

Canonical prompts are checked in code to be byte-identical to the training prompts before any generation.

## Two kinds of removal, kept apart

| | Marker (primary) | Field removed (robustness) |
|---|---|---|
| What changes | The content is replaced by `none`; the field label and layout stay | The whole field, label included, is deleted |
| B without history | `Goal: <goal>` / `Previous actions:` / `none` (I1_Bm) | `Goal: <goal>` (I1) |
| B without goal and history | `Goal: none` / `Previous actions:` / `none` (I0_Bm) | no fields (I0) |
| C without instruction | `Instruction: none` (I0_Cm) | no fields (I0) |
| Seen in training? | `Previous actions: none` yes, for B (first steps of episodes). `Goal: none` and `Instruction: none` never. | Never for B or C. The resulting text is A's training prompt. |

Why the marker is primary: it removes the content and keeps the layout the checkpoint was trained on, so the change in accuracy is less mixed up with a change of format. Why the field-removed version is also run: it gives every model the same text in a column of the matrix, and it shows how much the choice of removal matters. The two are never averaged.

A caution that applies to both: `none` is itself a word the model reads. A model could treat `Instruction: none` as an instruction. The comparison of marker against field-removed shows how large that effect is.

## Substitution

| ID | For | Text | Format seen in training? |
|---|---|---|---|
| I2 | C | goal + previous actions, in B's format | no (C never saw `Goal:` or `Previous actions:`) |
| I1 | C | goal, in the goal-only format | no |
| I1_Cs | C | the goal placed after `Instruction:` | layout yes, content type no |
| I3 | B | step instruction, in C's format | no; reported as OOD |

All substituted text is the dataset's own. Nothing is paraphrased or generated.

## Causality of history

History is the targets of the up-to-three steps immediately before the current step in the same episode, in order, as compact JSON. Checked against the source records for all 1,290 evaluation steps: no step has the current or a later action in its history, and no episode has gaps.

## Leak guards

- A prompt builder is called with a dictionary that contains only the fields its intervention is allowed to see. The target, the probe category and the scoring fields are not in it.
- After the run, every saved prompt is compared with the specification and searched for fields it should not contain.

What the guards cannot remove: the dataset's own text often names the answer. The step instruction contains the typed text in 53 of 53 typing steps and the app name in 41 of 45 open-app steps; the goal contains them in 52 and 39. That is information the task legitimately provides.

## Image-swap control (exploratory)

The checkpoint's native text with the screenshot of a step from a different episode (fixed pairing; the donor step is saved with each prediction). It is the only cell type where the image is not the step's own. Preprocessing is unchanged. It measures what the model can do without the right screen.

## Not done

- No previous screenshots are supplied in any condition; history is text.
- No intervention shuffles or corrupts text (for example a goal from another episode). That would test whether the model reads the text, which the removal conditions already bound.

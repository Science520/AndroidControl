# Annotation reduction strategy

Projects 1–13 and every existing annotation are untouched. Nothing was created, modified or deleted in Label Studio for this reassessment; Project 12 was only exported (read-only) to `audit/project12_export_20261125.json`.

## What the Project 12 annotations show (45 of 160 tasks done, one annotator)

- **Cost:** 5.7 hours in total; median 3.8 minutes and mean 7.6 minutes per task. Finishing the remaining 115 would take roughly 7 to 15 more hours.
- **Relation validity:** 40 of the 44 same-screen, different-target candidates on exact or pixel-near states were approved (91%; a 95% Wilson interval is roughly 79–96%). The one embedding-only candidate reviewed was rejected.
- **Box quality:** the machine proposal windows were almost never tight (overinclusive or containing several controls in most tasks), and you drew 81 corrected boxes. That is where the time went.

## Recommendation: pause Project 12

- **Pause it.** The question it answers (are mined same-state relations valid?) is settled well enough for the pixel-level tier, and the recommended paper does not depend on relation labels.
- **Keep what is done.** The 40 approved pairs are useful as a small human-verified "same screen, different instruction" slice for error analysis. Their episodes must be removed from training pools.
- **Do not resume** the remaining 115 tasks (paraphrase, history-dependent, conflict and ambiguous buckets) unless you decide to keep a relational appendix. Those buckets are the ones with weak machine evidence, so their review is the least likely to pay off.
- **Do not continue** Project 10 (AITW authoring, 100 tasks, 0 done) or Project 11 (superseded).

## Which annotation is indispensable

Only one small audit: does the sufficiency profile mean what the paper says it means? A reviewer will ask whether "screen-sufficient" steps are really obvious from the screen, and whether "unresolved" steps are noisy labels or just hard.

## Proposed audit (not created; awaiting your approval)

- **Size:** 120 steps, 30 from each of four profile cells: screen-sufficient, history-decisive, step-instruction-decisive, unresolved.
- **Sampling:** uniformly at random within each cell from the train pool, fixed seed, at most one step per episode, cell hidden from the annotator, order shuffled.
- **Form:** three single-choice questions, no boxes:
  1. Is the recorded action a valid response to the step instruction on this screen? (yes / no / cannot tell)
  2. Knowing only the episode goal, could you choose this action from the screenshot? (yes / no / cannot tell)
  3. Would the previous screen or action change your answer to 2? (yes / no)
- **Cost:** about one minute per step, so 2 to 3 hours.
- **What it yields:** a label-validity rate per cell (with n=30 the 95% interval is about ±15 points, enough to tell 90% from 60%), and a human check of the screen-sufficient and history-decisive labels.
- **Extension only if needed:** 20 more per cell if two cells come out within each other's intervals. A second annotator on 40 steps for agreement, if a co-author is available.

## Can relations be mined automatically, and can review be limited to uncertain cases?

- Pixel-level same-state relations can be accepted automatically with a stated error rate from the 44 reviewed (about 9% rejected), reported as machine candidates plus an audited precision, never as ground truth.
- Embedding-only relations should not be used at all.
- For the recommended paper no relation needs review. If a relational appendix is kept, review a random 10% sample to track precision. The four rejections so far do not point to an obvious uncertain subset: three were on byte-identical states.

## Total human time for the recommended paper

About 3 hours of new annotation, against the 7–15 hours needed just to finish Project 12.

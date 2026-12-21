# When shortened logs shorten actions

The mixed arm passed both v7 criteria on the existing 277-episode R panel. Each of ten parents yielded three paired continuations with the same training order and labels. Each mixed update used two type-only examples and two complete examples. The strongest supported claim is reduced omission with a bounded mean cost under complete histories for this model and panel.

| Outcome | Complete training | Type-only training | Mixed training | Mixed minus complete, pp (95% CI) |
|---|---:|---:|---:|---:|
| Omission on prose with event requested | 188/5,540 | 0/5,540 | 0/5,540 | −3.39 [−5.32, −1.47] |
| Agreement on complete histories | 6,057/16,620 | 5,609/16,620 | 6,014/16,620 | −0.26 [−0.84, 0.32] |
| Agreement on type-only histories | 4,914/16,620 | 5,547/16,620 | 5,567/16,620 | +3.93 [1.70, 6.16] |
| Extra fields on records with status | 1,780/11,080 | 2,674/11,080 | 1,606/11,080 | −1.57 [−4.53, 1.39] |

Only the first two rows govern the joint decision. The first change was negative in ten of ten seeds, with paired two-sided p=.003146 and a mixed rate below 1%. The second lower limit exceeds −2 pp. Its two-sided test against zero is not the noninferiority test. These are paired intervals conditional on the screens. All 30 small capability checks passed. We retained all seeds. Resampling seeds and whole task templates in a separate exploratory analysis yields [−5.44, −1.63] and [−1.26, 0.77] pp respectively.

## Where the benefit stops

* Mixed training improved complete-log agreement by 2.44 pp [1.66, 3.21] over type-only training. Both recorded zero omissions under shortened records. The mixed model still emitted the irrelevant status key 1,135 times in 11,080 replies. The earlier type-only arms also emitted it numerically more often than their control. This does not establish general schema learning.
* The reminder yielded 842 omissions among 11,080 type-only event requests against zero for mixed training. Secondary intervals are unadjusted. The mixed model produced 1,572 more valid disagreements across all type-only cells than the complete control.
* The field interaction on N was +11.09 pp across ten seed pairs. The first seed alone gave +0.18 pp using historical cells and +0.80 pp when all five cells were batched together. Of 3,372 repeated replies, 13 changed omission status. This is a limited check on batching.
* Earlier v6 transfer remains 0/4. The v6 cost and prose reversal are exploratory. R contains 58 task templates and 276 of its 277 episodes use a template present in N. The v7 comparison does not establish new-task, cross-family or online success.

## Execution and audit

The protocol was committed in a101bb6 before the first lease. The throughput amendment 6d19ba1 preserved four 144-reply prefixes, allowed for 192 additional in-flight replies and changed evaluation batches before resuming. Both parsers checked all 195,782 completed replies. All 210,000 training exposures passed trace checks. No sealed test data were accessed.

| Phase | Exposures | Completed replies | Upper charge | GPU hours |
|---|---:|---:|---:|---:|
| 1b | 0 | 50,782 | 50,974 | 4.7842 |
| 2 | 210,000 | 145,000 | 145,000 | 27.7502 |

Cumulative conservative totals are 796,208 exposures, 899,674 generations and under 181.83 GPU hours. All 74 handoffs were verified including four interrupted jobs. The independent monitor recorded 33,410 samples per card. No unassigned sample showed zero utilization. Loading and release produced transient zeros during reservations. A fresh terminal check found the original supervisor, one context per GPU and no leases. All four cards read 88% on three samples.

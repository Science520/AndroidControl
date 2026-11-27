# Originally-correct subset analysis

Several prior sensitivity studies (Agent-ScanKit among them) evaluate input removal only on examples the model originally got right. This file reports that subset next to the full sample. **The full sample remains the primary result.** "Originally correct" is defined per checkpoint: the step was correct under that checkpoint's own native input. Rates pool the three seeds; intervals resample episodes with the seeds kept together. Numbers: `supplement_results.json` (`originally_correct_subsets`).

| Checkpoint and input | All steps: accuracy | Originally correct: still correct | Originally wrong: now correct |
|---|---|---|---|
| **C** (native 85.4) | | | |
| instruction → `none` | 11.2 | 10.6 (8.0 to 13.3) | 14.6 (8.8 to 21.1) |
| instruction field deleted | 16.7 | 17.1 (13.8 to 20.3) | 14.2 (8.8 to 20.3) |
| goal + history instead | 35.1 | 36.7 (32.1 to 41.2) | 25.5 (18.1 to 33.2) |
| goal instead | 36.9 | 40.2 (34.8 to 45.4) | 17.2 (11.0 to 24.5) |
| wrong screenshot | 34.4 | 38.1 (33.0 to 44.0) | 13.2 (7.7 to 19.6) |
| **B** (native 62.2) | | | |
| goal and history → `none` | 26.7 | 36.4 (31.1 to 41.6) | 10.9 (8.0 to 14.2) |
| history → `none` | 37.4 | 55.6 (48.6 to 62.7) | 7.5 (4.8 to 10.7) |
| history field deleted | 51.1 | 74.1 (69.2 to 78.7) | 13.2 (9.7 to 16.9) |
| goal → `none`, history kept | 34.8 | 49.1 (43.8 to 54.5) | 11.4 (8.2 to 14.8) |
| step instruction instead (OOD) | 75.4 | 84.6 (81.0 to 88.0) | 60.3 (54.7 to 66.2) |
| wrong screenshot | 18.0 | 25.5 (20.5 to 30.8) | 5.6 (3.6 to 7.8) |
| **A** (native 31.7) | | | |
| goal added (OOD) | 50.0 | 86.4 (81.0 to 91.2) | 33.0 (28.8 to 37.6) |
| goal + history added (OOD) | 48.9 | 76.5 (69.7 to 82.6) | 36.1 (32.1 to 40.4) |
| step instruction added (OOD) | 75.1 | 87.8 (83.0 to 91.9) | 69.2 (65.1 to 73.6) |
| wrong screenshot | 6.6 | 11.9 (8.1 to 15.9) | 4.2 (2.7 to 5.7) |

## What the subset shows that the full sample hides

1. **Removal is not only loss.** When model C loses its instruction, 14.6% of the steps it originally got wrong become right. They are wait steps: the model's no-instruction default is "wait". A study restricted to originally-correct examples would report a retention of 10.6% and never see this.
2. **Added information also breaks things.** Giving model A a goal fixes 33% of its errors and breaks 14% of what it had right; goal + history breaks 24%. Giving model B a step instruction breaks 15% of its correct steps while fixing 60% of its errors. The net change understates how much the behaviour moved.
3. **Subset and full-sample conclusions agree in direction everywhere.** For model C the two are almost the same number because it was right 85% of the time to begin with. For model A they differ most, because 68% of its steps are in the "originally wrong" group that the subset drops.

## Consequence for comparison with prior work

Retention on originally-correct examples is the quantity comparable to Agent-ScanKit-style numbers: model C keeps 10.6% (marker) or 17.1% (field deleted) of its correct steps without the instruction, and 38.1% without the right screen. Those figures should be cited with the caveat above, and never in place of the full-sample change.

# H4 pre-registration: redundancy metrics and tests

Version `h4-v1`, fixed 28 November 2026 at 09:34 UTC, while the mix50 and lowlevel training runs were in their first minutes and no new checkpoint existed. Code: `h4_redundancy_metrics.py` (sha256 `5f55d6fb…`); values: `h4_metrics.json` (sha256 `966f4aa8…`).

## What is and is not blind

- **Blind:** everything about mix50 and lowlevel. Step-level relations between any metric and any model's correctness have not been looked at for any checkpoint.
- **Not blind:** for the existing A, B and C checkpoints I have already seen recovery by action type (typing 75%, app-opening 63%, clicks 26%). That is where "the argument is in the goal" came from. So the confirmatory tests are the ones on the new checkpoints and the within-action tests, which use variation I have not examined.

## Metrics, from the raw dataset only

| Metric | Defined for | Definition |
|---|---|---|
| R1 argument in goal | typing and app-opening steps | the typed text or app name, normalised, is a substring of the goal |
| R2 instruction–goal overlap | all steps | share of the step instruction's content words (stop words and action verbs removed, lists fixed in the code) that also occur in the goal; "high" if above the training-subset median, 0.333 |
| R3 goal + history predicts the action type | all steps | a text-only classifier trained on the 4,000 training steps predicts the true action type from goal + history |
| R4 history repeat | steps with history | the target action type equals the previous action's type |

Thresholds and the classifier were fixed on development data (the 4,000-step training subset and the 600 probe-labelled training steps). No embedding model is used: none is on the server and none will be downloaded for this.

## Is there enough variation to test? (validation set, counts only)

| Action | n | R1 yes / no | R2 high / low | R3 yes / no |
|---|---|---|---|---|
| click | 420 | – | 145 / 268 | 236 / 184 |
| scroll | 86 | – | 53 / 16 | 45 / 41 |
| type | 53 | 52 / 1 | 48 / 5 | 14 / 39 |
| open app | 45 | 39 / 6 | 43 / 2 | 12 / 33 |
| wait | 56 | – | 28 / 27 | 4 / 52 |
| back | 29 | – | 0 / 23 | 1 / 28 |

**R1 cannot be tested on AndroidControl.** Only 7 validation steps lack the argument in the goal (1 typing, 6 app-opening). The step-level test of "the goal substitutes where it contains the argument" has to be made on GUIOdyssey (48 typing steps with, 66 without) or not at all.

Clicks give usable variation for R2 and R3.

## Tests fixed now

Outcome: step correctness when the goal is given in place of the step instruction (cell `I1`; and `I2`, goal + history, as secondary). Models: C (existing), mix50 and lowlevel (new), with A as the control that never trained on text. Seed-averaged per-step scores, paired episode bootstrap, three seeds also shown separately.

1. **T-click-R2 (primary).** On click steps, accuracy with the goal is higher when instruction–goal overlap is high than when it is low. Support: difference of at least 10 points with an interval excluding zero, in mix50 and lowlevel. Refuted: interval includes zero or the sign is reversed.
2. **T-click-R3.** Same contrast for R3 on click steps.
3. **T-all-R3.** Across all steps, stratified by action type (within-type differences weighted by the number of steps), R3 = 1 against R3 = 0.
4. **Control.** The same contrasts for A. If A shows the same difference, the relation is a property of the information in the goal and not of what fine-tuning did; that reading is fixed now.
5. **R1** is reported descriptively only (7 steps).

If T-click-R2 and T-click-R3 both fail, the conclusion is that H4 is not established on AndroidControl, and the by-action pattern seen earlier stays an untested observation.

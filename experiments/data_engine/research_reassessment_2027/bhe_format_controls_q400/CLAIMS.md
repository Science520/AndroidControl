# Claim checklist for the paper

| Decision | Claim and boundary | Supporting evidence |
|---|---|---|
| Retain | Tap-only deletion yielded more Sham omissions in compact JSON than in bare text. BHE narrowed this gap. | P1 focal L rows, 303 episodes. |
| Retain | Attaching synthetic status inside an action produced substantially more surplus fields than placing it in a separate object. BHE narrowed the gap. | P1 focal K rows, 400 episodes. |
| Retain | Matching the same 41 screens still reveals JSON failures. | P0 GR and V9, P1 Q4 and IN. |
| Narrow | The named subset favors single taps. Its conditional error rate is lower, with considerable uncertainty across episodes. | Named versus other selection rows, bootstrap columns. |
| Narrow | BHE improved unfiltered full agreement in some synthetically perturbed conditions. The largest improvement is sensitive to surplus filtering. | IN, TJ, TP, OUT arm contrasts in Y, filtered and A. |
| Narrow | Complete replay and reconstructed names each produced no invalid outputs on the eligible subset. A protective naming interaction remains unresolved. | RN and P1 matched estimates and transitions. |
| Narrow | Training can reduce schema failures under free decoding. Its incremental value under grammar remains unestablished. | Original GR tests and P0 overlap. P1 used free decoding only. |
| Remove | Shortened or extra-field JSON is prevalent in deployed interfaces. | Reconstructed examples and an interface audit cannot estimate frequency. |
| Remove | Names alone cause the difference or models causally imitate historical commands. | Semantic content, notation, length and brackets change. |
| Remove | The model resists recorded success feedback, improves live success or universally costs less. | Zero verified historical outcomes, no online or total-cost comparison. |

## Three reviewer questions

**Interface prevalence.** Real interfaces can record actions and outcomes, but the precise JSON edits here are experimental interventions. Interface examples supply motivation. A frequency claim would require representative logs with an explicit sampling frame.

**Roles of history and next command.** A historical entry can omit obsolete locators or describe a target retrospectively. A new executable tap requires current coordinates. Outcome metadata belongs to an earlier event. A field appropriate to that event can invalidate a new command. The TJ/TP and IN/OUT contrasts make these distinctions testable without requiring a claim about an internal copying mechanism.

**Value beyond grammar.** On the historical shortened and extra-field families the BHE-minus-Sham residual under grammar was +0.50 and −0.81 pp, respectively. Neither established a benefit after adjustment. The overlap tables distinguish syntax recovery from correctness. The free-decoding result matters for systems that use unconstrained outputs. Open grammar and filtering remain substantive comparators. The data do not establish that training dominates either in accuracy or cost.

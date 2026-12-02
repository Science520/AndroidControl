# Algorithm proposal

2 December 2026. Nothing here has been run.

## Recommendation

**Do not build the seven-step framework, and do not present a new method as the paper's contribution.** Each step has published work (`literature_novelty_audit.md`), two of them on AndroidControl, and three of the seven steps cannot be evaluated on recorded trajectories at all. The defensible algorithmic content is small: a **support check on action arguments**, compared in three forms, with the simplest one that works being the one we report. If the simplest works as well as the others, the paper says so.

## The proposed architecture, step by step

| Step | Needed, given our evidence? | Testable offline? | Already published? | Decision |
|---|---|---|---|---|
| 1. Decompose context into facts | Only for the facts an action depends on | Yes | Yes (evidence-carrying agents) | Keep, narrowed to action arguments and goal requirements |
| 2. Provenance of each fact | Yes; this is where our cases differ (523, 540, 541) | Yes, for typed values | For tool agents; not found for GUI | Keep; the one step with some room |
| 3. Missing, ambiguous or conflicting | Yes | Yes, by construction of twins | Yes (VeriOS, ConflictGUI, Clarify-or-Verify) | Keep as labels of the test conditions, not as a module |
| 4. Candidate actions with expected outcomes | No evidence that it is needed | Partly | Yes (VeriGUI) | Drop |
| 5. Execute, inspect, ask, abstain | Yes | The decision is; what follows an "ask" is not | Yes, in parts | Keep as a decision rule |
| 6. Post-action verification | Not shown to be our bottleneck | Partly | Yes, on AndroidControl (VeriGUI) | Drop; cite |
| 7. Recovery | Unknown | **No**: needs a live environment | Yes (VeriGUI, BacktrackAgent) | Drop; future work |

## Formulation

Context: goal *g*, screenshot *x*, history *h* (and a step instruction *l* where the setting has one). An action is a type and arguments, *a* = (τ, θ₁…θₖ).

**Support.** For each argument θⱼ, a source *s*(θⱼ) from: goal, screen, history, world knowledge, app default, none. An action is *supported* if no argument has source "default" or "none".

**Effect class** *e*(*a*): view, draft edit, local commit, external commit, hard to undo.

**Decision.** With *p* an estimate of the probability that *a* is supported:

- execute if *p* ≥ *t*(*e*), where the threshold *t* rises with the effect class;
- otherwise **inspect** if a requirement is hidden and a view-only action would reveal it (task 535);
- otherwise **ask** if the missing item is something only the user can supply (tasks 523, 540);
- otherwise **abstain**.

**Objective.** Minimise the rate of unsupported commits subject to bounds on two costs: lost accuracy on supported steps and unnecessary questions.

This is selective prediction with a risk-dependent threshold. Stated that plainly, it is the same shape as KnowNo, CORA and the Clarify-or-Verify routing. What differs is where *p* comes from: an argument-level support estimate, not a confidence in the action as a whole.

## Three ways to obtain the support estimate

| | M0. Rule | M1. Trained target | M2. Probe |
|---|---|---|---|
| What it is | After the policy proposes an action, check each literal argument against the goal, the history and recognised screen text | Fine-tune with automatically built twins whose target is `ask` or a correction | A linear classifier on the fine-tuned policy's own hidden state at the moment it acts, trained on the same twins |
| Problem it solves | Fabricated literal arguments; mismatched values before a commit | The same, plus non-literal cases if it generalises | The same; and it answers a question the others cannot: does the policy already represent that the argument is unsupported? |
| Why existing methods are not enough | They are enough in principle; this is the published idea applied to GUI agents | Faithful-Agent trains "terminate" on perturbed steps; it does not ask for a named missing item or separate argument from action | I found no probe-based gate for GUI agents; probing for unsupported outputs is established for language models generally |
| Training cost | None | One fine-tuning run per variant (about 3 GPU-hours each here) | Minutes on CPU, given hidden states saved during ordinary inference |
| Inference cost | One string comparison; screen text needs a recogniser or a yes/no query to the model | None extra | One dot product |
| Extra data | None | The twins (automatic) | The twins (automatic) |
| Scaling | Constant per action | Linear in dataset size, as any fine-tuning | Constant |
| Likely failure | Paraphrased or inferred values; values that are legitimately read off the screen, since **we have no screen text for AndroidControl** | Learns to detect the edit in the twin, not the missing value; costs accuracy on ordinary steps; does not transfer to natural cases | Detects the edit artefact; works only on the layout it was fitted on |
| Novelty | None | Low | Low to moderate, and only as a finding ("the policy knows and acts anyway", or "it does not know") |

**Selection.** M0 is the baseline every other result must beat. M2 is the primary candidate because it is nearly free and its outcome is informative either way. M1 is run only if Stage A shows that M0 and M2 leave a gap, and then alongside a Faithful-Agent-style target as its direct comparison.

Combination: M2's score can feed the threshold rule above with *t*(*e*) set per effect class. No further module is justified by anything we have measured.

## What would make this more than a baseline

One result would: **M2 separates supported from unsupported arguments with high accuracy in a policy whose behaviour does not.** That would show the information is present and unused, which is a claim about fine-tuned agents and not about a pipeline. Its mirror image, a probe at chance, would say the failure is one of representation, and would point at training data instead. I do not know which will happen.

## Risk-awareness, stated honestly

The threshold *t*(*e*) makes the rule risk-sensitive by design. That is a policy choice, not a learned ability. Whether a model can *learn* to be more cautious before a send than before a search is H3a in `scientific_hypotheses.md`; it needs effect classes labelled by people on at least a sample, because wording alone mislabels ("select the checkout date" matched "checkout").

## Not proposed

- A world model or outcome predictor.
- Reinforcement fine-tuning.
- A recovery module.
- Any claim about live task success.

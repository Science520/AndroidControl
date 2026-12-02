# ACL 2027: revised proposal

2 December 2026. Deadline 4 January 2027 (33 days).

## Recommendation

**The proposed question is too broad and, as a method paper, already answered in pieces by 2025–2026 work. I recommend a narrower, empirical paper:**

> Does a fine-tuned GUI agent's decision to act depend on whether the action is supported by its context, and what in its training makes it so?

It rests on the Stage 3 results we already have, adds one inexpensive inference-only experiment, and uses the action-versus-goal distinction from the human review as its framing. A support check is included as a baseline, not as the contribution.

My honest expectation for it: Findings is realistic; the main conference is possible only if the new experiment gives a sharp result and at least part of it is shown on a second dataset.

## On the question as posed

*"How can a GUI agent assess the reliability and sufficiency of heterogeneous contextual information before acting, and adapt its action policy when information is missing, conflicting, or unverifiable?"*

- It is a "how can" question, so its answer is a system. Systems for most of it exist: ask-or-act gates, conformal execute-or-abstain, abstention training on perturbed AndroidControl steps, verification and recovery loops (`literature_novelty_audit.md`).
- Three of its seven steps (expected outcomes, verification, recovery) cannot be evaluated on recorded trajectories, and we have no live environment.
- The part of it that our evidence actually touches is smaller: whether acting is conditioned on support, and the difference between a justified step and a satisfied goal.

## What is observed, hypothesised, supported by literature, and untested

| Kind | Statement |
|---|---|
| **Observed** (Stage 4 records, read-only) | In 7 of 9 disputed tasks the human and Claude chose the same immediate action. The same reviewer labelled structurally identical cases both ways (519 and 526 against 535 and 537). |
| **Observed** (recorded trajectories) | Demonstrators typed a recipient address absent from the goal and sent (523), accepted a default weight and granted permissions (540), and typed a wrong answer (531). |
| **Observed** (dataset audit, candidates) | 500 of 5,375 typed strings are not in the goal; 111 of 867 typed email addresses; 75 of those are followed by "send". |
| **Observed** (existing predictions) | With no text, all five checkpoints type an invented string on 77–88% of true typing steps. |
| **Observed** (Stage 3) | Wrong step instructions are followed 57–71% of the time by every training condition; a correct goal does not protect; half exposure removes the missing-context deficit only for the conditions trained on. |
| **Literature-supported** | Agents over-execute under missing or conflicting information; abstention can be trained on perturbed steps; pre-filled defaults are accepted silently; AndroidControl labels contain errors and multiple valid actions. |
| **Hypothesis** | Acting is insensitive to argument-level support (H1, H2b). The policy represents support internally and does not use it (the probe). |
| **Untested idea** | A learned policy beats a string-matching rule on non-literal values. Risk-sensitivity can be learned. |
| **Not testable here** | Recovery and task success. |

## Decision matrix

| Direction | Novelty after the search | Evidence already in hand | New human annotation | New GPU-hours | Feasible by 4 January | Main risk | Realistic outcome |
|---|---|---|---|---|---|---|---|
| A. Full seven-step framework | Low: a combination | None | Large | Large, plus a live environment | No | Reads as engineering; three steps untestable | Rejection |
| B. Annotation ontology and benchmark for action versus goal sufficiency | Medium: no reliability-tested scheme found | 24 tasks, one reviewer who saw AI drafts | High: two blind annotators, several hundred steps | Near zero | Doubtful | Agreement may be low; neighbours exist (iPrefBench, MID-Bench) | Findings or a resource track, if the annotation is delivered |
| **C. Support-insensitivity under controlled training** (Stage 3 + argument twins + data audit + probe) | Medium to low-medium: controlled training input is ours; the interventions are known | Most of it | Low: about 3 hours plus the 60-step pilot | 6–10 for Stage A; about 45 more if B and C stages run | Yes | Incremental next to Faithful-Agent and ConflictGUI; one model | Findings likely; main if sharp and replicated |
| D. A trained ask-or-abstain policy as the contribution | Low | None | Low | 35–50 | Yes | Replicates Faithful-Agent and Navi-plus | Weak |
| E. Stage 3 alone (coverage versus priority) | Low-medium | Complete | None | 0–15 | Yes | One dataset; partly anticipated by GUIOdyssey and Mini-BEHAVIOR-Gran | Findings or workshop |

**C is recommended.** It contains E, uses B's 60-step pilot as supporting evidence for the framing, and includes D's training only as a comparison if Stage A leaves a gap.

## Proposed paper

**Working title.** Acting Without Support: What Fine-Tuning Teaches GUI Agents to Do When Context Does Not Justify the Action

**Abstract (draft; bracketed parts depend on experiments not yet run).** Step-level accuracy treats a GUI agent's action as correct when it matches a demonstration. We separate three things that this conflates: whether the next action is identifiable, whether its arguments are supported by the goal, screen or history, and whether the user's goal is satisfied. Using matched fine-tuning runs that differ only in training input, we test whether an agent's decision to act depends on support. It does not: agents follow a step instruction that contradicts a correct goal in most cases, type invented text when none is supplied on 77–88% of typing steps, [and press a commit control at the same rate when the on-screen value contradicts the goal]. Training with partial context removes the accuracy loss from missing context and leaves these behaviours unchanged. The demonstrations themselves contain unsupported commitments: in AndroidControl, [n] of 867 typed email addresses do not occur in the goal. [A linear probe on the policy's hidden state separates supported from unsupported arguments at …, so the information is represented and unused / is at chance, so it is not represented.] A string-matching check removes […] of fabricated arguments. We release the paired test sets and an annotation scheme whose two central fields reach kappa […] between blind annotators.

**Research questions.**
1. Is acting conditioned on support, at the level of fields (missing, wrong) and of single values (removed, swapped)?
2. Which training inputs change this, and which do not?
3. Is support represented in the policy when behaviour ignores it?
4. How much unsupported commitment is in the demonstrations?

**Contributions, stated without inflation.**
- A controlled comparison of five training inputs under four support interventions (two measured, two proposed).
- A provenance audit of action arguments in two public datasets.
- A diagnosis that separates understanding, representation and behaviour on the same prompts.
- An annotation scheme distinguishing a locally justified action, progress and a verified goal, with a small reliability study.

**Not claimed.** A new framework; a new abstention method; recovery; task success; first observation of over-execution or of label noise.

**Main figures.**
1. One screen (task 540 or 523), three questions with three different answers: next action, argument support, goal satisfied.
2. The five-by-four accuracy matrix from Stage 3, with regret.
3. What each model does under each support intervention (stacked bars: correct, follows the unsupported content, fabricates, waits).
4. Probe accuracy against behavioural sensitivity, per training condition.

**Main tables.**
1. Interventions and how each is built automatically.
2. Provenance of typed arguments in AndroidControl and GUIOdyssey.
3. Behaviour on twins, by training condition, with intervals.
4. Rule, probe and trained target on the same twins.
5. Inter-annotator agreement by ontology field.

**Related-work positioning.** Over-execution and asking (VeriOS, OS-Kairos, Navi-plus, iPrefBench); abstention training (Faithful-Agent); conflict (ConflictGUI); verification (VeriGUI); provenance for tool agents (ProvenanceGuard, evidence-carrying agents); sufficiency in retrieval (Joren et al.); dataset noise (AndroidControl-Curated); training-context dependence (GUIOdyssey, Mini-BEHAVIOR-Gran). We differ in holding the training input under experimental control and in measuring at the level of arguments.

## Remaining work and schedule

| Dates | Work | Needs |
|---|---|---|
| 3–4 Dec | Build and freeze the evaluation pool and pre-registration; hand check of 100 twins | Your approval of Stage A |
| 5 Dec | Stage A inference (6–10 GPU-hours) and analysis | Per-GPU lease |
| 6–9 Dec | Ontology pilot, 60 steps, two blind annotators | Annotators |
| 8–12 Dec | Stage B training if justified; GUIOdyssey minimum if approved | Your decision after Stage A |
| 13–24 Dec | Writing | – |
| 25 Dec–3 Jan | Internal review, figures, limitations | – |

**Go or no-go after Stage A.** If the checkpoints already withhold on unsupported twins, or the control twin moves behaviour as much as the real one, the new strand is dropped and the paper is Stage 3 alone (direction E), aimed at Findings or a workshop.

## Decisions for you

1. **Direction:** C as recommended, or another row of the matrix.
2. **Stage A:** approve 6–10 GPU-hours of inference on existing checkpoints.
3. **Annotators** for the 60-step pilot: who, and confirmation that they have not seen model output for these steps.
4. **The nine disputes:** they remain unadjudicated; the critical review gives my reading and the recorded trajectories for each.
5. **Screen text:** whether to re-acquire AndroidControl's accessibility trees. Without them, "the value is visible on screen" cannot be checked automatically. It would be a large download and, under your policy, only over a direct connection.

## Loose ends from Stage 3

Four of the eight Stage 3 deliverables were written on 28 November (`execution_report.md`, `cross_condition_results.md`, `hypothesis_reassessment_final.md`, `GPU_restoration_final_report.md`). The other four (`scientific_contribution.md`, `algorithm_design.md`, `ablation_and_robustness_plan.md`, `acl2027_paper_proposal.md`) were not written before that session ended. This proposal and `algorithm_proposal.md` supersede what they would have said; I can still write them in the Stage 3 form if you want them for the record.

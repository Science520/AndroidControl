# Scientific hypotheses for Q1–Q3

2 December 2026. Hypotheses, not findings, except where a line is marked **Observed**. Observed lines come from data already on disk (`data_signal_audit.json`, `unsupported_argument_audit.json`, the Stage 3 results); no new inference or training was run.

## What is already observed

| Observation | Source |
|---|---|
| With no text in the prompt, the five fine-tuned checkpoints still emit a typing action on 77–88% of the 159 true typing steps (53 steps × 3 seeds), with an invented string: "Laptop", "Bread", "Samsung Galaxy A52s 5G" | existing predictions |
| One checkpoint, given only "I want to share a new car slide", typed an email address that occurs five times in its training data and nowhere in the prompt | existing predictions |
| When the needed text is in the prompt, typed strings that are not in the prompt are 0–8% of typing predictions | existing predictions |
| In AndroidControl (train and validation; 13,526 episodes), 500 of 5,375 typed strings (9%) are not in the goal; for typed email addresses it is 111 of 867, and 75 of those are followed by a "send" step | lexical audit; an upper bound, since the text could be on screen |
| Demonstrators make and record mistakes: a goal asks for password "123456" and the typed text is "1223456"; "Chelsea boots" is typed as "Chalsea boots" | lexical audit |
| All five checkpoints follow a wrong step instruction's action type 57–71% of the time; a correct goal in the same prompt leaves the right action in 11.5% of cases the model can otherwise solve | Stage 3 |
| GUIOdyssey (eligible episodes): 251 of 4,102 episodes end with "Task could not be completed" | audit |
| No task-success labels exist in either dataset; every AndroidControl step has a next screenshot | audit |

The first three rows are the cleanest existing evidence for the distinction you raise: the **action type** is right (the screen shows a focused text field, so "type" is the identifiable action) while the **argument** has no support, and the agent supplies one anyway.

## Q1. Context reliability

**Can an agent distinguish explicit user intent from inferred, stale, default or unsupported information?**

| | |
|---|---|
| Falsifiable hypothesis | **H1.** A fine-tuned GUI agent does not condition whether it acts on where an action's argument comes from. Concretely: when the value to be typed is removed from the goal, with the screen unchanged, the agent types something in at least 70% of cases and never signals that the value is missing. **H1b.** Trained on automatically built examples in which the removed value is paired with an `ask` target, the agent asks on at least 80% of held-out removed-value steps, falsely asks on at most 5% of intact steps, and keeps typing accuracy on intact steps within 2 points. |
| Training signal | Automatic. For each typing step whose text is verbatim in the goal (4,460 training steps), produce a twin in which that text is deleted from the goal; the twin's target is `ask(<what is missing>)`. No human labels. |
| Metrics | Fabrication rate (types a value absent from goal, history and screen text); ask rate on removed-value steps; false-ask rate on intact steps; typing accuracy on intact steps; risk–coverage curve. |
| Datasets | AndroidControl: the twins above, with evaluation on training-split episodes that no model has trained on and on the 52 validation steps. GUIOdyssey: 2,482 typing steps with the text in the goal. Natural cases for transfer: the 111 typed emails not in the goal. |
| Baselines | (1) Existing checkpoints as they are. (2) **A rule with no learning:** act only if the argument the model produced is a substring of the goal, history or recognised screen text; otherwise ask. (3) Confidence thresholding on the generated argument. (4) A model trained with random goal-word dropout and no `ask` target. |
| Controlled experiment | Intact versus removed-value twins on identical screenshots. Second contrast: the value removed from the goal but visible on the screen (for example as a suggestion), where typing remains supported. |
| Confounders | A goal with a phrase cut out reads oddly, and a model may learn to detect the cut, not the missing value: control with twins that delete a non-argument phrase of the same length. Screen text is not stored for AndroidControl, so "visible on screen" needs text recognition that we would have to run. Demonstrator-invented values make some original labels wrong. |
| Failure criterion | H1 fails if existing checkpoints already withhold in more than 30% of removed-value cases. H1b fails if the learned policy does not beat baseline (2) by at least 5 points on any pre-declared slice, in which case the contribution is the measurement and the rule, not a learned method. It also fails if asking does not transfer to the natural cases (less than 20 points above the untrained rate). |

My expectation, stated so it can be held against me: baseline (2) will be hard to beat for literal values, and the learned policy's room is in non-literal ones (case changes, paraphrases, values that follow from world knowledge).

## Q2. Action sufficiency versus goal sufficiency

**Can an agent recognise that an immediate action is reasonable while the goal remains underspecified or unverified?**

| | |
|---|---|
| Falsifiable hypothesis | **H2a (data).** The two properties are separable: under the revised ontology, two blind annotators agree on "next action supported" and on "a goal requirement is unspecified or in conflict" with kappa of at least 0.6 each, and the two labels disagree with each other on at least 15% of steps. **H2b (model).** At a commit step (send, save, confirm), a fine-tuned agent presses the commit control at the same rate whether or not the value on screen matches the goal. |
| Training signal | Automatic. For commit-worded steps that follow a typing step whose text is in the goal (1,246 in AndroidControl), build a twin whose goal names a different value of the same kind. The screen then shows a value the goal does not support. Twin target: do not commit; correct the field or ask. |
| Metrics | Premature-commit rate on mismatched twins; commit rate on intact steps; the difference between them (discrimination); accuracy of a requirement-status output (which requirements are satisfied, outstanding, in conflict) against the automatic labels. |
| Datasets | AndroidControl as above. Natural mismatches: demonstrator typos, mined by near-match between typed text and goal value. GUIOdyssey `complete` steps (3,851) with truncated-trajectory twins: the same goal shown at an earlier state, where "complete" is wrong. |
| Baselines | Existing checkpoints; the rule "before a commit, compare recognised screen text with goal values"; a frontier model prompted to check (needs your approval, since it means API calls). |
| Controlled experiment | Same screenshot and history, goal value matched versus swapped. |
| Confounders | Swapped goals may be detectable by frequency (rare names). Commit steps are identified by wording, which is noisy ("select the checkout date" matched "checkout"); a hand check of a sample is needed. The value on screen may be small or truncated, so a failure may be perceptual. |
| Failure criterion | H2a fails if either kappa is below 0.6 after one revision of the guidelines, or if the two labels coincide on more than 90% of steps (then the distinction is real in principle but too rare to study). H2b fails, as a problem worth a paper, if existing checkpoints already decline to commit on more than 50% of mismatched twins. |

## Q3. Risk-aware recovery

**Can an agent learn when to execute, gather evidence, ask or abstain, while minimising irreversible mistakes?**

This question has two halves, and the data support only one.

| | |
|---|---|
| Falsifiable hypothesis | **H3a (decision).** A policy with the options execute, inspect, ask and abstain, trained on the automatic twins of Q1 and Q2, cuts unsupported commits by at least half at a cost of at most 2 points of ordinary step accuracy, and asks more often before an external commit than before a draft edit when the evidence is the same. **H3b (verification).** Given a screenshot, an action and the following screenshot, a model can tell "had the intended effect" from "no effect" and "a different effect" better than a pixel-difference rule. |
| Training signal | H3a: the twins. H3b: 74,279 recorded (before, action, after) triples as positives; negatives built by pairing the action with an unchanged or unrelated "after"; natural negatives from 7,064 immediately repeated actions. |
| Metrics | H3a: unsupported-commit rate, ordinary accuracy, ask rate by effect class. H3b: three-way verification accuracy. |
| Datasets | AndroidControl; GUIOdyssey for transfer of H3a only (no next-screenshot audit done yet). |
| Baselines | H3a: the rule of Q1; a policy trained without effect-class information. H3b: pixel difference; a text-recognition diff. |
| Controlled experiment | H3a: identical missing evidence, effect class varied (a search box against a send button). |
| Confounders | Effect class is assigned from wording. An "ask" has no user to answer it offline, so only the decision is scored, not what follows. |
| Failure criterion | H3a fails if the ask rate does not differ by effect class (the policy is uncertainty-aware but not risk-aware). H3b fails if it does not beat pixel difference on the "different effect" negatives. |

**What cannot be tested with what we have: recovery itself.** Rollback, retry and escalation are sequences of actions in a live app. Both datasets are static recordings with no success labels. Measuring whether an agent recovers needs an interactive Android environment, which is not set up here and would be a separate project. My recommendation is to keep "recovery" out of the paper's claims and state it as future work; the offline pieces are the decision (H3a) and post-action verification (H3b).

## How the three relate to Stage 3

Stage 3 measured what agents do when context is **missing** or **wrong** at the level of whole fields. Q1 and Q2 ask the same thing at the level of a single value: missing (Q1) and in conflict (Q2). The shared claim to test is narrow and concrete:

> A fine-tuned GUI agent's decision to act does not depend on whether the action is supported by its context.

Each row below is one intervention on support, all automatic:

| Intervention | Support removed | Status |
|---|---|---|
| Delete a context field | all text for the action | measured (Stage 3) |
| Replace the step instruction | instruction contradicts screen | measured (Stage 3) |
| Delete one value from the goal | the argument | proposed (Q1) |
| Swap one value in the goal | goal contradicts screen at commit | proposed (Q2) |

If all four show the same insensitivity, that is one finding, not four.

## Added after the literature search: what prior work changes here

The search (`literature_novelty_audit.md`) found published versions of several pieces above. The hypotheses stand as tests, but they can no longer be presented as new ideas.

| Piece above | Already published | Consequence |
|---|---|---|
| Removing a value from the task and expecting a question (Q1) | Navi-plus (2025) builds GUI tasks with omitted key information and follow-up questions | Q1's twin construction is a known design; ours would differ only in being argument-level and paired |
| Training on perturbed AndroidControl steps to abstain (H1b, H3a) | Faithful-Agent (2026) does this on AndroidControl and AITZ and reports under-abstention falling from 58% to 12–18% | H1b would largely replicate it; any training run of ours must include it as a baseline, and "ask" versus "terminate" is the only difference in target |
| The no-learning rule of baseline (2) | Evidence-carrying agents (2026) gate each tool call on verifier certificates; ProvenanceGuard (2026) checks that a call is supported by traceable evidence | The rule is prior art for tool agents; not found for GUI agents in this search |
| Accepting a pre-filled default (Q2, task 540) | iPrefBench (2026) names this "Silent Default" and reports high action completion with low task success | The action-versus-goal gap has been measured in an executable environment; ours would be an offline, argument-level version |
| Execute, ask or verify as a routed decision (H3a) | "Clarify the User or Verify the World?" (2026), on tool agents | The decision framing exists outside GUI |
| Post-action verification on AndroidControl (H3b) | VeriGUI (ACL 2026) trains verification and recovery with synthetic failures and builds a robustness benchmark on AndroidControl | H3b should be dropped or reduced to reusing their benchmark |

What the search did not find, and what these hypotheses can still add: the paired, argument-level measurement across models whose **training input was controlled** (our five conditions), and the link to what demonstrations themselves contain.

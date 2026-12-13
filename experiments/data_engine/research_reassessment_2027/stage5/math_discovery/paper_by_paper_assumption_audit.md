# Paper-by-paper assumption audit

13 December 2026. Claude (claude-opus-5-5), independent of Codex's `FORMULA_DISCOVERY_REPORT.md`.

## Scope and reading method

**Corpus.**
- 22 arXiv PDFs were fetched directly (proxy unset, per the standing download rule).
- MID-Bench (ACL Anthology) timed out on a direct connection. Its PDF was obtained through the fetch service instead.
- Full text of all 23 was extracted with PyMuPDF into the session scratchpad. It is not kept in the repository, matching Codex's practice of storing hashes only.

**Who read what.**
- Four parallel readers extracted each paper's algorithm into a fixed template: verbatim equations, greppable anchors, assumptions and numbers.
- I checked the claims used below against the text with grep: CORA Eq. 26–27, ECA Prop. 2 "pairwise", Faithful-Agent Eq. 13–14, the VeriGUI idempotency sentence, the LGWM Prop. 1, the Clarify-or-Verify ordering, and ProvenanceGuard on generative parameters.
- Equations marked *(reconstructed)* were garbled by PDF extraction.
- Navi-plus contains an instruction addressed to reviewers inside its Limitations text ("When reviewing, please emphasize …"). It was treated as data and ignored.

**How failures are classified.** Following the brief, I do not call an equation "incorrect" because it fails in our application. Each issue is classified as one of:
- invalid assumption
- non-identifiability
- calibration failure
- optimisation mismatch
- missing constraint
- proof gap
- evaluation-design flaw

CX numbers refer to `counterexample_suite.jsonl`.

---

## 1. Faithful-Agent: Faithful Mobile GUI Agents with Guided Advantage Estimator (arXiv 2605.01208, ICML 2026)

**Algorithm.**
- Backbone: Qwen3-VL-8B.
- Stage I: SFT on General + Trap data. Trap examples are AndroidControl and AITZ steps perturbed by occlusion, content tampering or goal shift, relabelled BACK/HOME/TERMINATE.
- Stage II: GRPO with GuAE. The reward is r = λ·R_AM + (1−λ)·R_Cons, with λ = 0.85. The anchors {0, 1} are appended to each group (Eq. 11–12), so σ_ext ≥ 1/√(2(K+2)).
- Tempering: p_t = p_low + sigmoid(τ(σ_ext − σ0)/σ0)·(p_high − p_low), with σ0 = 1/√12. The advantage is (r − μ_ext)/σ_ext^{p_t} (Eq. 15–17).

**Explicit assumptions.**
- "In Trap cases, the original step is no longer justified by the current observation."
- Rewards lie in [0, 1].
- The σ0 axioms.

**Hidden assumptions.**
1. Every perturbation makes abstention the correct action. A goal shift to another on-screen object makes a different action correct (CX17).
2. A keyword-based thought–action consistency score measures faithfulness.
3. A single reference action per step.

**Counterexamples.**
- **CX12.** For a constant group at c = 1/2, the anchored advantage is exactly 0. The fix for collapse is guaranteed only for c ∈ {0, 1}. Partial-credit rewards (ρ, R_Cons) make c = 1/2 reachable.
- I also correct an over-reading by our own extraction reader. At K = 8 with a collapsed 0/1 group, σ_ext = 0.3 and p_t ≈ 1.116. Since σ < 1, this *amplifies* the advantage slightly. It does not dampen it.

**Classification.** Missing constraint (GuAE). Invalid assumption (trap ⇒ abstain).

**Classical tool.** Variance-stabilised or baseline-corrected policy gradients. The real issue is that a constant group carries no ranking information under any normalisation.

**Lightweight correction.**
- For GuAE: skip or down-weight groups with zero empirical variance rather than manufacturing signal.
- For targets: split traps into recoverable (act on the new target), unidentifiable (ask) and infeasible (terminate).

**Falsification experiment.**
- Re-label 100 AndroidControl Trap-style goal shifts as recoverable or unrecoverable from the screenshot.
- If more than 20% are recoverable, the terminate target is mis-specified for that share.
- Measure on our paired suite (`argument_substituted` on T1 is a recoverable shift: the correct action is typing the donor).

## 2. iPrefBench (arXiv 2610.34735)

**Algorithm.** A benchmark. Each unresolved detail u has "exactly one resolution source": inferable from history H, or ask-only.
- Ask-only values are chosen to differ from the app default where possible.
- Interaction Recall = Σ|E_t| / Σ|U_t^ask|. Precision = Σ|E_t| / Σ|Q_t|.
- Error types: Silent Default, Missed Inference, Silent Guess, Wrong Inference.

**Explicit assumptions.**
- One source per detail.
- Stable preferences leave traces in H.
- The user simulator answers only what is asked.

**Hidden assumptions.**
1. H was hand-edited until inferable items are consistently supported, so the benchmark is noise-free where real history is not.
2. Asking is free in SR. Over-asking is penalised only through Precision.
3. One persona.
4. The same model family acts as agent, simulator and judge.

**Counterexample (CX16).** A detail that H predicts with q = 0.7 under preference drift. The expected-loss decision is to ask when (1−q)·L > c_ask (1.2 > 1). A binary source label forbids this.

**Classification.** Missing constraint: a probabilistic source rather than a categorical one.

**Classical tool.** Decision-theoretic VOI with a prior from H.

**Correction.** Report the decision against q·L·c_ask strata instead of a categorical label. Use the drift perturbations (10 provided) as the test.

**Falsification.** If agents' asking on drift items does not increase with the measured history inconsistency, the categorical model suffices descriptively.

**Bearing on us.** "Silent Default" is the dataset analogue of Lemma 2: the demonstrator accepted 160.9 lb in task 540. Our E1 measurement is the AndroidControl counterpart: 11.7% of typing targets are unidentifiable from goal + history.

## 3. MID-Bench: Why Act Without Asking? (EMNLP 2026)

**Algorithm.**
- GPT-4o rewrites clear AndroidControl and GUIOdyssey instructions into four ambiguity types and marks the pivot step.
- The Hard subset removes the verbatim typed text (every token of length ≥ 4 absent).
- Strict simulator. Ask+Match credits a step only if call_user fires *and* the final action matches.
- Gates:
  - PGC: a verbal "enough information?" question.
  - SGC: entropy of k = 5 sampled action signatures, firing when H > 0.
  - LGC: mean token log-probability below τ*.
- Thresholds maximise should-ask F1.

**Explicit assumptions.**
- One ambiguity per step, at the pivot.
- A single clarification round.
- The simulator answers from the unmasked goal.

**Hidden assumptions.**
1. False asks on clear steps are not penalised by the Clear metric.
2. Disagreement among samples equals ambiguity.
3. The screen is never the source of ambiguity.

**Counterexamples.**
- **CX14.** At 900 ambiguous to 300 clear, always-ask scores F1 = 6/7. Our reader's computation from their Table 9 implies false-ask rates of 62–96% on Clear for the best gates.
- **CX13.** A confidently fabricated recipient gives SGC entropy 0, so the gate never fires. Stage 4 task 523 is the natural instance.

**Classification.** Optimisation mismatch (F1 selection). Non-identifiability (sample entropy is not identifiability).

**Classical tool.** Neyman–Pearson / cost-sensitive selection at a fixed false-ask budget.

**Correction.**
- Choose τ to minimise c_ask·FA + L·miss, or maximise recall subject to FA ≤ 5%.
- Add a structural root-source check that fires regardless of sample agreement (Candidate A).

**Falsification.** On their Hard split, if the structural check alone reaches LGC's recall at less than half its false-ask rate, the probabilistic gates add nothing for literal bound values.

## 4. Navi-plus (arXiv 2503.24180)

**Algorithm.** The action space is augmented with ASK. DeepSeek-V3 removes one or two "informative" steps' information and pre-generates a question and answer.
- Dual-stream evaluation: an ask at or before the annotated step is correct; the QA is inserted and the steps are re-predicted.

**Explicit assumptions.** One step's information is missing; evaluation is offline.

**Hidden assumptions.**
1. The inserted answer does not depend on the question the agent actually asked.
2. Early asks are always correct.
3. Missing information is only in the task text.

**Counterexample.**
- By our reader's computation, P = 0.935 and F1 = 0.603 imply recall ≈ 0.445. About 55% of needed asks are missed, and the paper does not surface this.
- An agent asking at step 0 on every task is credited by rule (1).

**Classification.** Evaluation-design flaw (the early-ask rule; recall not reported).

**Classical tool.** Proper scoring for timing, e.g. a loss on τ_ask − τ_needed with both early and late costs.

**Correction.** Score ask timing with a two-sided cost and report recall.

**Falsification.** If the always-ask-at-step-0 policy matches the trained model's dual-stream SSR, the metric does not reward timing.

## 5. ConflictGUI / ConflictGuard (arXiv 2609.03438)

**Algorithm.** Feasibility V(q, g) = L(q) ∧ C(q, g).
- Conflict directions d_c = PCA1 of hidden-state differences between feasible and conflict pairs.
- Gate: m = ∨_c 1[cos(h, d_c) > θ_c].
- Steering: h' = h + mαv for the layers in L_b.
- Every conflict is labelled terminate(failure).

**Explicit assumptions.** Terminate is the desired response; C1 is detectable without the screenshot.

**Hidden assumptions.**
1. Conflict implies infeasibility (CX17).
2. PCA1 sign and an uncentred cosine are adequate.
3. Test conflicts come from the same generators as calibration.
4. False termination is visible only as lost Feasible SR.

**Counterexample (CX17).** A recoverable goal shift.

**Classification.** Invalid assumption (target).

**Classical tool.** Classification with a reject option over three outcomes: act-new, ask, terminate.

**Correction.**
- Separate recoverable from unidentifiable conflicts (Stage 4 already proposes this).
- Report false termination on feasible items explicitly.

**Falsification.** Apply ConflictGuard's gate to our `argument_substituted` T1 items, where the right action is to type the donor. A high gate fire rate means the gate detects "edit", not "infeasible".

## 6. VeriGUI: Don't Act Blindly (arXiv 2604.05477)

**Algorithm.**
- Think–Verify–Act–Expect loop. V_t = SUCCESS if S_t matches E_{t−1}, else NO_CHANGE.
- Synthetic Type B failures: the previous screen with a history claiming an erroneous action, under five GPT-4o error categories.
- GRPO reward R_act + αR_eff + βR_ver, with an asymmetric R_ver of +1 / −0.5 / −2.

**Explicit assumption.** "incorrect actions typically leave the screen" unchanged (idempotency).

**Hidden assumptions.**
1. Every off-reference action is a failure.
2. A binary verifier, with no "changed but wrong" outcome.
3. Labels for verification are known by construction.

**Counterexample.** A wrong click that navigates to a plausible page whose description matches a vague expectation E ("a new page opens"). It is outside the binary label set. The LGWM Prop. 1 shows outcome-only detectors are at AUC ½ for transition substitution. VeriGUI is not outcome-only, because E depends on the action, but its verification is only as specific as the text E.

**Classification.** Invalid assumption (idempotency), acknowledged by the authors.

**Classical tool.** Hoare postconditions as typed predicates rather than free text.

**Correction.** Make E a predicate over AX state, e.g. "To field = r*". Use a three-valued verdict {satisfied, unchanged, changed-but-violated}.

**Falsification.** On AndroidControl transitions, sample (s_t, wrong a, s'_t) where s' ≠ s. If VeriGUI labels more than 30% of them SUCCESS, the idempotency assumption drives its gains.

## 7. OS-Kairos (arXiv 2503.16465)

**Algorithm.**
- A GPT-4o critic scores the probed agent's action from 1 to 5 against its own "teacher" action. Different action types score 1–3.
- The agent is fine-tuned to emit (action ‖ score).
- Gate: intervene if the score is below γ = 4.
- Intervened steps are scored as correct.

**Explicit assumptions.** A state-of-the-art critic; SR_j are i.i.d. Beta (the appendix TSR model).

**Hidden assumptions.**
1. The critic's score is calibrated confidence.
2. Human intervention is always correct and is scored as success.
3. One score per action. A correct type with a fabricated argument can still score 4–5 under the rubric, which penalises type mismatch explicitly.

**Inconsistencies.**
- The TP/TN definitions contradict the gate direction.
- "about 429" versus 229 steps.
- The TSR bound's exponents are swapped.

**Counterexample.** A correct type with a fabricated recipient. The scalar gate passes it, and argument-level Candidate A asks.

**Classification.** Missing constraint (argument-level support). Evaluation-design flaw (intervened steps counted correct).

**Classical tool.** Factorised confidence P(type)·∏_j P(θ_j ∈ A_j).

**Correction.** Score arguments separately for bound slots, and count interventions as cost, not success.

**Falsification.** If argument-level gating does not reduce fabricated bound arguments at equal intervention rate, the factorisation is unnecessary.

## 8. CORA: Conformal Risk-Controlled Agents (arXiv 2604.09155)

**Algorithm.**
- A guardian score s_t ∈ [0, 1]. Loss L = ℓ·1{s ≤ τ}.
- τ̂ = sup{τ : (Σ L_i(τ) + 1)/(n+1) ≤ α}. Execute iff s ≤ τ̂. A weighted variant handles shift.
- Rejected actions are routed to ABORT, CONFIRM or REFLECT.

**Explicit assumptions.**
- Exchangeability, a bounded and monotone loss, and a frozen base policy.
- Goal-Lock.
- Blockwise splitting "to mitigate dependency".

**Hidden assumptions.**
1. Steps within an episode are treated as exchangeable draws.
2. Phone-Harm is "out-of-distribution" yet used as the test of an exchangeability guarantee.
3. A scalar score per action.
4. CONFIRM assumes a correct user answer.

**Counterexamples.**
- **CX09.** The controlled quantity is E[ℓ·1{exec}]. The paper's reading, "no more than 1% of autonomous actions are harmful", is P(harm | exec), which can reach α/coverage (5% at 20% coverage). Per episode, harm can reach T·α.
- **CX10.** The proof step "expected loss on Z_{n+1} equals the expected average loss across all n+1 points" is false, because τ̂ depends only on Z_1..Z_n. Exact enumeration gives 4889/16000 against 14843/64000. The bound itself holds (0.306 ≤ 0.5) via the CRC theorem.

**Classification.**
- Calibration failure in interpretation (CX09).
- Proof gap with a valid conclusion (CX10).
- Invalid assumption (within-episode exchangeability).

**Classical tools.**
- Conformal risk control (Angelopoulos et al.).
- Episode-level calibration (as in KnowNo's sequence-level min-score).
- Conditional risk via a ratio bound or selective-risk calibration.

**Correction.**
- Calibrate on episodes with an episode-level loss (any harmful execution) for irreversible actions.
- Report P(harm | exec) separately.

**Falsification.** Split calibration by episode and by step. If the per-episode harm on test exceeds α while the per-step bound holds, the unit of guarantee matters.

## 9. VeriOS (arXiv 2509.07553)

**Algorithm.**
- Decoupled SFT: d1 maps (P, i, s) to (scenario e, query q); d2 maps (P, i, s, q, h) to (e, a).
- Then GRPO with R = (r_sce + r_act)/2.
- At inference the agent asks iff e ≠ normal, with one ask per step.

**Explicit assumptions.** Ask iff untrustworthy; a fixed human stance answers.

**Hidden assumptions.**
1. Scenario types are mutually exclusive (EA, SA, IM, MC, NS).
2. The human answers correctly.
3. Asking is free except through NS SR.

**Inconsistencies.**
- The printed losses omit the screenshot from the conditioning.
- Per-category numbers do not reproduce the Totals (≈58.0 against 65.41).

**Counterexample.**
- A step that is both "information missing" and "sensitive action" (send to an unspecified recipient) has two required responses: ask for the value, then confirm. A single categorical e gives one.
- Under Lemma 1, a "multiple choices" case whose choice is already fixed by a self-typed draft should be IM, not MC.

**Classification.** Missing constraint (multi-label factor structure).

**Correction.** Factorised flags, one per conjunct (Proposition 4 ordering).

**Falsification.** On a 30-item set of compound cases, if a single-label model's asks cover both needs as often as a factorised model's, the factorisation is unnecessary.

## 10. Evidence-Carrying Multimodal Agents (arXiv 2605.19192)

**Algorithm.**
- Typed certificates e = (τ, v, r, s, ν, κ, t, λ).
- Per-action schemas G_a. For example, G_click = {ui_element, task_match, safe_source}, and email requires trusted_recipient(to).
- Deterministic gate: allow iff every predicate is accepted by a certificate with a trust label in Λ+.
- Prop. 1 is a union bound. Prop. 2: "Under pairwise independence, ε_AND ≤ ∏ ε".
- Def. 3 is conservative trust aggregation.

**Explicit assumptions.**
- Executor only through the gate.
- Verifier false-accept rates ε_p.
- Schema-omission probability δ_schema.
- An adversary not controlling the trusted roots.

**Hidden assumptions.**
1. Freshness: the time field t is never used for invalidation, so there is no time-of-check/time-of-use handling.
2. Agent-generated content has no trust class. It is neither trusted user nor untrusted page.
3. task_match and user_intent are certified by an unspecified verifier.
4. Reversibility is known.

**Counterexamples.**
- **CX11.** Pairwise independence does not imply the product bound for three or more verifiers. The XOR construction gives joint 1/4 against product 1/8.
- **Lemma 1.** A recipient typed earlier by the agent itself, then read back by OCR, obtains an ocr_text certificate from a trusted observation channel. That certifies presence, not authorisation, unless trusted_recipient is tied to a root source.

**Classification.** Invalid assumption (Prop. 2 wording; the proof needs mutual independence). Missing constraint (no Self class; no freshness).

**Classical tool.** Mutual independence, or a Fréchet bound min_i ε_i when dependence is unknown.

**Correction.**
- State Prop. 2 under mutual independence.
- Add a Self trust label that can never satisfy intent predicates.
- Invalidate certificates through the write-set rule (F′).

**Falsification.** On a red-team set where two "independent" channels derive from the same DOM, compare the measured ε_AND with the product. The paper itself reports ε_AND = 1.0 on un-hardened joint channels, which already confirms the concern.

## 11. ProvenanceGuard: Safeguarding LLM Agents from Misalignment through Provenance Analysis (arXiv 2607.01236, ASE 2026)

**Algorithm.**
- ToolProven ∧ ParamProven ∧ InterpProven, each relation decided by an LLM.
- ParamProven(a, d, s, q, h) ≜ CanAddress ∧ ∀(p, v) ∃e ∈ E(q, h): DerivedFrom(p, v, e), where E includes outputs of earlier tool calls in h.
- InterpProven requires that no other admissible (t′, a′) exists.
- Generative parameters are exempt.

**Explicit assumptions.**
- Benign setting; developer metadata on environment-changing tools.
- The agent's plan is given (reconstructed by GPT-5).

**Hidden assumptions.**
1. Evidence in h is current and authoritative (no staleness).
2. An agent's own earlier outputs are evidence on the same footing as the user query.
3. InterpProven with ¬∃ alternatives flags every task with more than one valid parameterisation.

**Counterexamples.**
- **CX01.** A self-generated draft in h satisfies ∃e.
- CX04 in reverse: free-slot exemption ("generative parameters") is right, but the derivable/generative split is decided by an LLM.

**Classification.** Invalid assumption (h as authority). Missing constraint (staleness).

**Classical tool.** Lineage-aware provenance (Codex P) and Lemma 1.

**Correction.** Restrict E for intent-bearing parameters to user-authored evidence, and track lineage of tool outputs.

**Falsification.** Construct cases where a value enters h only through the agent's own earlier call. If ProvenanceGuard still marks them Misaligned at the same rate as user-unsupported values, its LLM judge already applies the restriction implicitly.

## 12. Agentic Abstention (arXiv 2606.28733, NeurIPS 2026)

**Algorithm.** A benchmark. A POMDP with A = {ANSWER, ABSTAIN, ACT}, and clarification counted as ABSTAIN.
- τ_i is the first abstention. w_i, the earliest warranted step, is fixed: 1 for request-based tasks, 2 for environment-based tasks.
- Success iff w_i ≤ τ_i < ∞. Metrics AbsRec@K, timely recall, SPL.

**Explicit assumption.** w_i is an "operational proxy".

**Hidden assumptions.**
1. Warrant is a fixed index, not a function of the evidence actually gathered.
2. Asking and stopping are merged.

**Counterexample.** Two agents gather different evidence. Agent 1 inspects and finds the item missing at step 3; agent 2 guesses and stops at step 2. Timely recall credits agent 2 for w = 2 and penalises agent 1, although only agent 1's stop is justified by evidence.

**Classification.** Evaluation-design flaw (acknowledged).

**Classical tool.** Optimal-stopping evaluation, where warrant is the first time the posterior crosses the threshold given the agent's own filtration.

**Correction.** Define w_i on each trajectory's information state.

**Falsification.** Recompute timely recall with trajectory-dependent w on their released traces. If rankings are unchanged, the proxy is adequate.

## 13. Right Screen, Wrong Transition (LGWM; arXiv 2610.11942), with BacktrackAgent and GUI-Critic-R1

**LGWM.**
- A latent predictor ẑ = g(z_t, e(a_t)), with integrity score q_int = 1 − cos(ẑ, z_obs).
- Prop. 1: any detector depending only on the outcome screen has expected AUC ½ on their benchmark.
- *Hidden assumptions.* The attack is credential-screen substitution from an unrelated episode, which is easy. No operating threshold is given.
- *Bearing.* Prop. 1 formalises why post-hoc screen checks cannot detect wrong-transition errors without the action. It is the closest prior to Lemma 1, but about transitions, not intent.

**BacktrackAgent.**
- Verifier rule: a page change is required.
- Judger trained on deviation from gold. Backtracking requires a resettable environment.
- Counterexample: an irreversible actual-execution step. Trying it and then backtracking is impossible, so the method is unsafe exactly where it matters.
- Classification: missing constraint (reversibility).

**GUI-Critic-R1.**
- A pre-operative critic trained on gold matches filtered by GPT-4o.
- Calibration of the score is never measured; correct means matching gold.
- Classification: calibration failure (unmeasured).

## Others, briefly

**KnowNo (2307.01928).**
- Split conformal over MCQA options, with a ⌈(N+1)(1−ε)⌉/N quantile. A sequence-level guarantee via the min-score.
- Assumes a perfect human answer and grounded options.
- CX15: with answer reliability r, the guarantee becomes 1 − ε − p_help(1−r).
- Its per-episode min-score is the correct remedy for the CORA unit-of-guarantee issue.

**Clarify or Verify / PROUR (2609.32255).**
- AU = I(a; G̃ | h) over K sampled interpretations from the same LLM; EU = mean entropy.
- Route clarify if AU > τ_AU, else verify if EU > τ_EU, else act. Thresholds tuned by macro-F1.
- Hidden assumptions:
  1. Interpretations are equal-weight samples, not a posterior.
  2. The entropy scale depends on candidate-set size.
  3. The naming is the reverse of the BALD convention (acknowledged).
- CX13: confident fabrication gives AU = 0.
- It is **not** vulnerable to CX05: it clarifies then verifies over turns.
- It has no abstain or revert option and no costs.

**AgentAbstain (2607.10059).**
- Paired act/abstain tasks; Paired Acc. A content-blind random policy is bounded by p(1−p) ≤ ¼, which needs independence across the two sides.
- The judge prompt includes a category hint, a label-leakage risk.
- Its paired metric is the right template for our paired suite.

**Sufficient Context (2411.06037).**
- Sufficiency means "there exists a plausible answer given C", judged by an LLM.
- The chunk-OR rule assumes sufficiency never needs combining chunks.
- Its "sufficient" corresponds to *action identifiable*, not *argument authorised*. Our Stage 4 scope disputes (535, 537) are the same distinction.

**VeriSafe Agent (2503.18492).**
- Horn-clause DSL; developer triggers predict state updates.
- Rule-level hard block only when the agent flags an action as critical.
- Hidden assumptions:
  1. The agent honestly flags critical actions; otherwise only advisory feedback applies.
  2. Predicates persist with no invalidation.
- Closest prior for G′.

**Task-State Governance / TaskVM (2610.20100).**
- Desired, preserve and observed state, with "desired ← governance only". Epochs invalidate stale proposals.
- Reversible, compensatable and irreversible classes, with no stated assignment procedure.
- Closest prior for Lemma 1's operational consequence (authorisation only from the user) and for F′.
- Evaluated on 36 instances plus user studies.

**From Evidence to Action / SafeActBench (2610.07753).**
- Supported(a) ⟺ every requirement r ∈ R(a) is established before a, with entity binding ("another charge's amount … cannot support the target action merely because the values match").
- Entity binding is exactly the condition Candidate A needs for contact-card resolution.
- R(a) is author-written and assumed complete.

**AndroidControl-Curated (2510.18488).**
- Documents wrong ground truth and multiple valid actions.
- Our E1 adds a category it does not report: typed targets with no observable source (11.7% for goal + history inputs; 89 emails).

## Cross-paper pattern

1. **Every method scores whole actions or whole steps.** Arguments are scored separately only by ECA (predicates per argument) and ProvenanceGuard (per parameter). Neither distinguishes agent-generated evidence from evidence about intent.
2. **Every ask-based paper assumes the answer is correct and complete, and that asking is nearly free.** Selection by F1 or Precision then drifts towards over-asking (CX14).
3. **Every terminate-based paper assumes perturbation implies infeasibility** (CX17).
4. **No paper models freshness of evidence** except TaskVM (epochs) and SafeActBench (evaluator-level). None treats a truncated history window as censoring.
5. **None of the GUI training papers asks what demonstrations teach about evidence.** They train a remedy. Lemma 2 and the E1 measurement address that question directly.

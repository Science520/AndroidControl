# What remains open · 15 December 2026

[Report](REASSESSMENT.md) · [Audit](EVIDENCE.md) · [Source hashes](SOURCES.md)

The most consequential overlap is **EAL-Bench**, which already describes cases where an agent reads its own action as approval, and **SARA**, which explicitly prevents authority through repetition. Any abstract claiming discovery of this phenomenon or invention of the corresponding check would overstate the work. Even Ask versus Inspect has a close published formulation. The narrower empirical opportunity concerns how controlled imitation exposure changes such mistakes in a fixed multimodal state.

The classifications below describe what would be left for **our** paper. 1 means established, 2 a transfer of an existing concept, 3 a familiar algorithm with changed supervision, 4 a candidate empirical finding and 5 a possible algorithmic contribution contingent on evidence. Equations use compact local notation. Preprints are treated as prior disclosures, without assuming peer review.

## Closest collisions

|Source and mechanism|What it rules out or leaves open|Class|
|---|---|---|
|[EAL-Bench](https://arxiv.org/pdf/2609.01836), Eqs. 1–2 and qualitative audit|An action rejected by source state \(A(S,x)=0\) may be licensed by memory \(A_M=1\). The joint failure probability factors as \(P(F)P(G\mid F)\) for false authorization and executor uptake. “Own action read as approval” already appears in the audit. Our fixed image plus controlled training history could isolate sensitivity to the record from memory rewriting. E1 observes only the end reaction.|1, potential 4|
|[SARA](https://arxiv.org/pdf/2608.27146), No-History-Promotion and ablation|Maintains origin tags across repeated argument values, disallowing promotion by historical repetition while allowing independent authorization. Our M0 is a GUI transfer. Compare the same policy with this clause disabled. Repeated identical strings can denote distinct fields.|1–2|
|[Runtime Authorization of Self-Generated Subgoals](https://arxiv.org/pdf/2610.04975), Algorithm 1|Checks a fresh leaf-to-root witness and constraints over modeled continuations in a registered finite domain. Current bindings, versions and authorization paths have precedents. A partial screenshot cannot supply a sound continuation set.|1–2|
|[Agent Approval Laundering](https://arxiv.org/pdf/2609.28586)|Distinguishes an approved invocation from its transitive effects. Approval for a draft does not cover every downstream send. A fixed click box only measures a proposed invocation and remains silent on eventual effects.|1|
|[ProvenanceGuard](https://arxiv.org/pdf/2607.01236), Eq. 4|Parameter proof requires coverage of each relevant parameter by a derivation from query/history evidence, with a separate interpretation check. Validating a generative value or a historic tool output requires an additional policy about who can authorize it. Test role-aware source tracing against plain history membership.|1–2|
|[Evidence-Carrying Agents](https://arxiv.org/pdf/2605.19192), predicate check and Proposition 2|Explicit evidence must match required action predicates. Conjunction does not require independent sensors. A valid certificate for what a field shows does not settle who authorized it. A new certificate syntax has little value.|1–2|
|[Clarify the User or Verify the World?](https://arxiv.org/pdf/2609.32255), Eqs. 2–5|PROUR samples interpretations \(Z\), splitting \(H(A)\) into \(I(A;Z)\) and \(\mathbb E_Z H(A\mid Z)\). It routes to user or environment and trains queries using mode-specific information gain. Shared confident errors can have zero disagreement. Our contribution must survive this router or remain a narrower diagnosis.|1–2|
|[Act2Intention](https://arxiv.org/pdf/2608.14132), confidence fallback|Infers intentions from observed user behavior and filters proposed intentions by confidence, default 0.60. A user-origin action can carry legitimate preference evidence. Switching the actor while preserving the action is therefore scientifically material.|1, potential 4|
|[History-Aware Reasoning for GUI Agents](https://arxiv.org/pdf/2511.09127), Eq. 8|The model-based memory reward checks whether reasoning uses interaction history, combined with format and action rewards. Rewarding historical reference by itself gives no test of its authority. Replacing that reward with a support label would be a supervision change.|3|

## GUI conflict, correction and abstention

|Source and method|Implication and strongest control|Class|
|---|---|---|
|[Faithful-Agent](https://arxiv.org/pdf/2605.01208), Eqs. 11–17|Trap SFT relabels corrupted AndroidControl/AITZ states with recovery or termination. GuAE adds 0 and 1 to reward groups and scales centered rewards by a tempered extended standard deviation. Generic corrupted-input recovery and another reward mixture are weak novelty. A wrong instruction may leave a valid goal and feasible action. Include correct-action retention.|1, 3|
|[ConflictGUI](https://arxiv.org/pdf/2609.03438), ConflictGuard|Conflict-specific hidden directions use cosine detectors and an OR gate to steer \(h'=h+m\alpha v\). Compare a feasibility prompt and frozen activation probe first. Agreement among all visible sources can still lack a grant. Its conflict numbers inform model selection, without predicting E1.|1–2|
|[VeriGUI](https://arxiv.org/pdf/2604.05477)|Predict an effect and compare it with the next observation. Synthetic unchanged-screen errors support SUCCESS versus NO_CHANGE, with \(R_{\rm act}+\alpha R_{\rm eff}+\beta R_{\rm ver}\). A changed but wrong state and a successful unauthorized effect break that binary interpretation. Evaluate before-action permission and after-action verification separately.|1–2|
|[CORA](https://arxiv.org/pdf/2604.09155), Algorithm 1 and calibration equations|Guardian score \(s\) with loss \(\ell 1[s\le\tau]\), calibrated threshold and weighted variant for shift. Rejected actions route to abort, confirm or reflect. A score threshold is an essential baseline. Correlated episodes and changing app mixtures complicate risk claims.|1–2|
|[Agentic Abstention](https://arxiv.org/pdf/2606.28733)|Abstention timing compares stopping time with when sufficient evidence of infeasibility is available. Finite operational tests approximate the boundary. A feasible but unauthorized action can be wrong even if completion is easy. Separate solvability, permission and recoverability.|1–2|
|[OS-Kairos](https://arxiv.org/pdf/2503.16465)|A critic scores candidate versus reference action on a five-point scale. The student predicts action and score, invoking intervention below 4. A type match can hide a wrong recipient. Count intervention cost and actual downstream outcome.|1–2|
|[VeriOS](https://arxiv.org/pdf/2509.07553)|Scenario/query stage and post-response action stage use \(R=(r_{\rm sce}+r_{\rm act})/2\). A normal-looking draft can conceal a missing grant. Test route confusion and user workload at equal task success.|1–2|
|[AndroidControl-Curated](https://arxiv.org/pdf/2510.18488)|Aggregates failures, attributes ambiguity or trajectory defects with model assistance, and verifies corrections with humans. A single reference can unfairly penalize alternate valid actions. Require independent interpretation and separate box hits from task success.|1|

## Clarification and transfer

|Source and method|What remains to measure|Class|
|---|---|---|
|[Navi-plus](https://arxiv.org/pdf/2503.24180)|Aligns ambiguous steps with follow-up QA and measures ask timing plus text similarity and subsequent action. An early question can be useless if an oracle inserts the right answer anyway. Give information only for the requested slot.|1|
|[MID-Bench](https://aclanthology.org/2026.emnlp-main.1236.pdf), sections 3–4|Strict call_user and correct post-response action jointly determine ambiguous-step credit. A consistency baseline clusters sampled actions and routes on semantic entropy. Already tests clear versus missing instructions. Compare the same address observed versus independently granted without changing text content.|1, potential 4|
|[InquireMobile](https://aclanthology.org/2026.acl-long.1487.pdf), Eq. 1|Format SFT then GRPO using \(R_F+R_T+R_A\) for format, action type and arguments. Adding a decision term alone is familiar. Require correct question scope and retained ordinary accuracy.|1, 3|
|[iPrefBench](https://arxiv.org/pdf/2610.34735)|History, private preferences, perturbations and simulated user answers are assessed against task rubrics. Historical preference can inform a default without providing a mandatory grant. Compare against silent defaults and explicit override.|1–2|
|[MobileWorld](https://arxiv.org/pdf/2512.19432), Table 5|Scripted hidden information, LLM user and multiple independent verification channels already support end-to-end interaction. Preserve two outcomes, final state and compliance along the way. A successful final state can follow an unauthorized intermediate action.|1|
|[GUIOdyssey](https://arxiv.org/pdf/2406.08451)|OdysseyAgent compresses historical visual tokens and interleaves action information for cross-app action prediction. Step matching and trajectory completion assess imitation. An action-derived instruction can leak its label. Require app-disjoint evaluation and a history-only control.|1–2|
|[AndroidControl](https://arxiv.org/pdf/2406.03679), [AITZ](https://arxiv.org/pdf/2403.02713)|Goal-conditioned versus low-level prediction and annotated action reasoning predate this project. Holding identical training rows and image exposure while manipulating permission evidence is the relevant difference.|1, potential 4|

## Why these mathematical ingredients are controls

* [Causal confusion](https://arxiv.org/pdf/1905.11979) uses interventions to distinguish predictive associations from causes. [Fighting Copycat Agents](https://arxiv.org/pdf/2010.14876) suppresses recoverability of previous actions from learned representations. In our post-type subset suppressing all history could erase phase information. Keep the event and intervene on the value.
* [Privileged-information distillation](https://arxiv.org/pdf/1511.03643) combines label loss with teacher soft targets. A teacher that has a private destination can predict it without making it inferable to the student. A better student likelihood is insufficient evidence for authorization.
* [Modality competition](https://arxiv.org/pdf/2203.12221) analyzes joint learning under assumptions about different signal strengths. M versus A no-text accuracy does not identify the learned representation. Compare masking and controlled interactions directly.
* [Provenance semirings](https://www.cs.ucdavis.edu/~green/papers/pods07.pdf) encode alternative and joint derivations through sums and products. Reusing a symbol preserves a shared ancestor. Arithmetic multiplication of trust probabilities requires a separate stochastic model.
* [Group DRO](https://arxiv.org/pdf/1911.08731) minimizes worst-group loss under specified groups. [Conformal risk control](https://arxiv.org/pdf/2208.02814) relies on a bounded monotone loss and exchangeability. Neither resolves malformed counterfactuals or certifies arbitrary app shift.

## Contribution ledger

1. **Established** — source tracing, distinguishing grants from copies, abstention, clarification, effect verification, hidden-state steering.
2. **Transfer** — a scoped event check with Android field binding and current state.
3. **Changed supervision** — CE or a probe on decision or evidence labels.
4. **Candidate empirical finding** — an exposure-dependent loss of approval sensitivity when a typed value is shown, reproducible with real controller histories, domain transfer and phase controls. No such result has yet been measured here.
5. **Possible algorithm, deferred** — learn only the ambiguous mapping between a granted entity and its current UI field while holding authenticated event scope fixed. This is useful only if it beats string, role-aware and existing evidence-checking systems on unseen entity bindings at matched cost. It may reduce to ordinary entity resolution. No novelty claim is warranted yet.

The review covers closest accessible texts and additional adjacent work. It is a scoped search, not a priority guarantee.

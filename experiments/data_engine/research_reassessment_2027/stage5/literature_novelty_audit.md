# Literature and novelty audit: evidence-grounded, risk-aware GUI agents

2 December 2026.

## Verdict

**The seven-step framework is an engineering combination of things that already exist. Each step has direct prior work from 2025–2026, most of it on GUI agents and some of it on AndroidControl itself.** Proposed as a method, it would be read that way by reviewers. What the search did not find is narrower, and is listed at the end.

## How this was done

1. A delegated reader searched the web across eight areas and returned about 110 leads.
2. I fetched 24 of them from arxiv.org myself, over a direct connection with the proxy disabled, and read every abstract. For five I also read the passages in the full text that bear on our plans.
3. Anything under "Leads only" was **not** opened by me.

The ACL Anthology is not reachable from this server without a proxy, so two leads that exist only there (MID-Bench, InquireMobile) are unverified. Venues below are as stated on the arXiv page I read; where the page names none, I write "arXiv".

## Verified by me

### Closest to the proposal

| Paper | Venue, year | Link | What it does, as read | What it takes from the proposal |
|---|---|---|---|---|
| **Faithful Mobile GUI Agents with Guided Advantage Estimator** (Hu et al.) | arXiv, May 2026 | arxiv.org/abs/2605.01208 | Builds "Trap" examples from AndroidControl and AITZ steps by "controlled instruction and UI perturbations" (occlusion, content tampering, goal shifts), where "the original step is no longer justified by the current observation and thus requires evidence-conditioned abstainment". Trains abstention by SFT then reinforcement fine-tuning. Under-abstention falls from 57.75% (base) to 12–18%. | Training an agent to withhold action when evidence is missing or conflicting, on our dataset. Target is terminate; there is no "ask" and no per-argument provenance. |
| **iPrefBench** (Ning et al.) | arXiv, Oct 2026 | arxiv.org/abs/2610.34735 | 130 underspecified tasks in an executable iOS environment with a simulated user. Each omitted requirement is "either history-inferable or ask-only". Error type "Silent Default": "the app's pre-filled value is accepted directly as fact". Agents reach action completion up to 91.6% with full task success up to 47.7%. | The pre-filled-default failure (task 540), the split between what can be inferred and what must be asked, and the gap between doing actions and satisfying the goal. |
| **Clarify the User or Verify the World? Uncertainty Routing for Proactive Agents** (Li et al.) | arXiv, Sep 2026 | arxiv.org/abs/2609.32255 | "uncertainty routing among ACT, CLARIFY, and VERIFY"; separates user-side ambiguity from "missing world-side evidence". Tool agents on τ-bench. | Steps 3 and 5 almost exactly, outside GUI. |
| **Do GUI Agents Know When Not to Act?** (ConflictGUI; Huang et al.) | arXiv, Sep 2026 | arxiv.org/abs/2609.03438 | Instruction-internal and instruction–screen conflicts; a "feasibility verification protocol" before acting; termination. Includes a LoRA fine-tuning baseline (read on 28 November). | The "conflicting" branch and pre-action checking. |
| **VeriOS** (Wu et al.) | arXiv, Sep 2025 | arxiv.org/abs/2509.07553 | Agent decides when to query the human; scenarios are environment anomalies, sensitive actions, "information missing and multiple choices". | Uncertainty typing and asking. |
| **CORA: Conformal Risk-Controlled Agents for Safeguarded Mobile GUI Automation** (Feng et al.) | arXiv, Apr 2026 | arxiv.org/abs/2604.09155 | "calibrate an execute/abstain boundary that satisfies a user-specified risk budget"; rejected actions routed to "confirm, reflect, or abort". | Risk-aware execute or abstain with guarantees. |
| **Don't Act Blindly** (VeriGUI; Zhang et al.) | ACL 2026 main conference | arxiv.org/abs/2604.05477 | Thinking–Verification–Action–Expectation loop; "Robust SFT with synthetic failure trajectories"; "a Robustness Benchmark based on AndroidControl". | Expected outcomes, post-action verification and recovery (steps 4, 6, 7), on our dataset. |
| **Task-State Governance** (TaskVM; Yang et al.) | arXiv, Oct 2026, "still under refinement" | arxiv.org/abs/2610.20100 | Task as an editable contract; "verifies outcomes through independent observation, and marks each action as reversible, compe[nsatable]…" | Verification and reversibility classes. |
| **Navi-plus** (2025) | arXiv, Mar 2025 | arxiv.org/abs/2503.24180 | Users "omit key information"; dataset "with GUI follow-up question-answer pairs". | Removing information from a GUI task and expecting a question. |
| **OS-Kairos** | ACL 2025 Findings | arxiv.org/abs/2503.16465 | "predicting confidence levels at each interaction step and … deciding whether to act autonomously or seek human intervention". | A scalar version of step 5. |

### Provenance and evidence

| Paper | Venue, year | Link | As read | Bearing |
|---|---|---|---|---|
| **Safeguarding LLM Agents from Misalignment through Provenance Analysis** (ProvenanceGuard) | arXiv, 2026 | arxiv.org/abs/2607.01236 | "determining whether a proposed tool call is supported by traceable evidence in the agent's context" | Per-action provenance checking exists for tool agents. |
| **Hallucination as Exploit: Evidence-Carrying Multimodal Agents** | arXiv, May 2026 | arxiv.org/abs/2605.19192 | "decompose each tool call into action-critical predicates, obtain typed certificates from constrained DOM/OCR/AX verifiers, and use a deterministic gate" | The rule "act only if each argument is certified from an observable source" is published. |
| **EVIDENT: Evaluating Evidence Grounding in GUI Agents** | EACL 2027 Findings | arxiv.org/abs/2611.20488 | Separates "surface task completion from evidence-grounded success" on web tasks | Evidence-grounded evaluation of GUI agents exists, for final answers. |
| **From Evidence to Action: How Tool-Using Agents Fail** | arXiv, Oct 2026 | arxiv.org/abs/2610.07753 | Agents "act before required evidence is established" | The diagnosis, for tool agents. |
| **AndroidControl-Curated** | arXiv, Oct 2025 | arxiv.org/abs/2510.18488 | Finds "ambiguities and factual errors" in AndroidControl; categories "Unclear Task", "Multiple Valid Actions", "Wrong Ground Truth"; states these "collectively affect over 70%" of samples (I did not establish the denominator) | Label noise and multiple valid actions in AndroidControl are documented. Unsupported arguments and unauthorised commitments are not among its categories, as far as I read. |
| **Learning Reliable GUI Agents under Imperfect Priors** | arXiv, Sep 2026 | arxiv.org/abs/2609.39547 | Agents should "learn to act correctly under imperfect priors" from retrieved knowledge | Reliability of one context source (retrieved knowledge). |

### Abstention, sufficiency, asking for help, risk

| Paper | Venue, year | Link | As read |
|---|---|---|---|
| **Sufficient Context: A New Lens on RAG Systems** (Joren et al.) | arXiv, Nov 2024 (the search reports ICLR 2025; not confirmed by me) | arxiv.org/abs/2411.06037 | "a new notion of sufficient context"; errors stratified by whether the context suffices. The conceptual ancestor of "sufficiency", for question answering. |
| **Agentic Abstention** (Luo, Wen, Wang) | NeurIPS 2026 | arxiv.org/abs/2606.28733 | "an agent can answer, abstain, or gather more information at each turn"; 13 systems, 28,000 instructions |
| **AgentAbstain** | arXiv, Jul 2026 | arxiv.org/abs/2607.10059 | Paired-task benchmark, eight abstention scenarios, 42 sandbox environments |
| **Robots That Ask For Help** (KnowNo; Ren et al.) | CoRL 2023 | arxiv.org/abs/2307.01928 | Conformal prediction so planners "know when they don't know and ask for help" |
| **LHAW** | arXiv, Feb 2026 | arxiv.org/abs/2602.10525 | Turns well-specified tasks into underspecified variants by removing "Goals, Constraints, Input[s]…" |
| **WebGuard** | arXiv, Jul 2025 | arxiv.org/abs/2507.14293 | 4,939 human-annotated state-changing web actions with risk levels |
| **BacktrackAgent** | arXiv, May 2025 | arxiv.org/abs/2505.20660 | Verifier, judger and reflector for "error detection and recovery" |
| **Right Screen, Wrong Transition** | arXiv, Oct 2026 | arxiv.org/abs/2610.11942 | A world model as verifier of GUI transitions |

## Leads only (reported by the search; not opened by me)

- Asking and ambiguity in GUI agents: MID-Bench, "Why Act Without Asking?" (reported as EMNLP 2026); InquireMobile (reported as ACL 2026); Mobile-Bench-v2 (2505.11891); AmbiBench (2602.11750); MobileWorld (2512.19432); BLIND-ACT (2510.01670); ADeptS-Bench (2608.26204).
- Abstention and selective prediction: Wen et al., "Know Your Limits" (TACL 2025); Kamath et al. (ACL 2020); Geifman and El-Yaniv (NeurIPS 2017); R-Tuning (NAACL 2024); AbstentionBench (2506.09038).
- Uncertainty: Introspective Planning and Uncertainty of Thoughts (NeurIPS 2024); Argus (2606.25760); SafeGround (2602.02419); "Uncertainty Decomposition for Clarification Seeking in LLM Agents" (2606.19559).
- Safety and reversibility: InferAct (reported as EMNLP 2025); VeriSafe Agent (2503.18492); ToolEmu; R-Judge; MobileSafetyBench; OS-Harm; GoEX; "There Is No Turning Back" (NeurIPS 2021); GateArena.
- Verification: GUI-Critic-R1 (2506.04614); GUI-Reflection; V-Droid; WebDreamer; MobileDreamer.
- Clarification in general: CLAMBER (ACL 2024); "Clarify When Necessary"; AmbigQA (EMNLP 2020); UserBench.

The search could not confirm: ClarQ-LLM, ClarifyBench, Ask-Bench, AgentIF, and infeasible-task splits in AndroidWorld or AndroidLab.

## The pipeline, step by step

| Step | Closest verified prior work | Status |
|---|---|---|
| 1. Context decomposition into facts | Evidence-carrying agents (action-critical predicates); VeriSafe Agent (lead) | Exists for tool and web agents |
| 2. Provenance of each fact | ProvenanceGuard; evidence-carrying agents; iPrefBench (inferable versus ask-only) | Exists for tool agents; **not found as a tagged output of a GUI agent** |
| 3. Missing versus ambiguous versus conflicting | VeriOS; ConflictGUI; "Clarify or Verify" | Exists |
| 4. Candidate actions with expected outcomes | VeriGUI (Expectation); world-model verifiers | Exists |
| 5. Execute, inspect, ask or abstain | "Clarify or Verify" (three of the four, tool agents); CORA; OS-Kairos; Faithful-Agent; Agentic Abstention | Exists in parts; **no GUI work found that scores all four options together** |
| 6. Post-action verification | VeriGUI; TaskVM; BacktrackAgent | Exists, including on AndroidControl |
| 7. Recovery | VeriGUI; BacktrackAgent; TaskVM | Exists |

## Hypotheses about what is still open

These are absences in one search, not established gaps.

1. **A measured, annotatable split between "the next action is identifiable" and "the goal is sufficiently specified".** iPrefBench measures the consequence (action completion against task success) in a live environment; I found no annotation scheme with reliability figures.
2. **Per-argument provenance inside a GUI agent or a GUI dataset:** which typed values and selections come from the goal, the screen, history, or nowhere.
3. **Unsupported commitments in the demonstrations themselves.** AndroidControl-Curated documents wrong labels and multiple valid actions. Our audit adds a different kind: demonstrators typing recipient addresses the goal never gave (111 typed emails, 75 followed by send), accepting defaults, granting permissions. I found no paper reporting this.
4. **Interaction history as an unreliable or truncated source.** Task 535 was "insufficient" only because the prompt showed three past actions. Nothing direct was found.
5. **What training input does to these behaviours.** Every paper above evaluates public agents or trains a remedy. None varies the training context under matched budgets and reads off the effect, which is what our Stage 3 runs do.

## What must not be claimed

- That deciding between acting, asking and abstaining is a new problem for GUI agents.
- That training on perturbed steps to abstain is a new method (Faithful-Agent), or that removing task information to elicit questions is (Navi-plus).
- That post-action verification on AndroidControl is new (VeriGUI).
- That the pre-filled-default failure is newly identified (iPrefBench).
- That AndroidControl's labels are newly found to be noisy (AndroidControl-Curated).

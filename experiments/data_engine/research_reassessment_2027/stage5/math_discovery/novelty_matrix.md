# Novelty matrix

13 December 2026, Claude (claude-opus-5-5).

## Evidence base

- **Full texts read (23 papers).** Every paper named in the brief except "relevant world-model and recovery work", which is covered by LGWM, BacktrackAgent, GUI-Critic-R1 and VeriGUI. Also: KnowNo, Sufficient Context, AgentAbstain, VeriSafe, TaskVM, SafeActBench, Uncertainty Decomposition, and HalluClear (2604.17284, fetched 13 December).
- **Abstract- or listing-level only.** Codex's `lead_followup.md` leads, and the ~70 remaining leads in `literature_novelty_audit.md`.
- **Targeted web searches (13 December, two queries)** for causal confusion or copycat behaviour in GUI agents, and for hallucinated or privileged typed arguments.
  - They returned the general imitation-learning literature: de Haan et al. 2019; Wen et al., NeurIPS 2020, "Fighting Copycat Agents"; Chuang et al. 2022.
  - They returned HalluClear, whose "Privileged Zone" names errors that are inevitable under partial observability.
  - No GUI paper applying causal confusion to agent drafts or history was found.

**These are absences in a bounded search, not established gaps.**

## Verdict scale

- **None.** The method or result appears in prior work.
- **Low.** A known tool is applied with a stated residual difference.
- **Moderate.** No direct precedent found, but close neighbours exist.
- **Not established.** Searched too narrowly to say.

## Matrix

| Idea | Closest verified prior work (exact reference) | Overlap | Residual difference | Verdict |
|---|---|---|---|---|
| **Lemma 1**: self-generated observations carry no information about intent | Data-processing inequality / d-separation (textbook). TaskVM 2610.20100: "desired ← governance only". ECA 2605.19192: trust labels, "The component that proposes an action cannot also certify the fact that authorizes it" | The lemma is textbook. TaskVM and ECA enforce the consequence architecturally | Neither classifies the agent's own drafts or history as a provenance class. ProvenanceGuard 2607.01236 Eq. 4 treats prior outputs in h as evidence | **None** (math); **Low** (application to drafts) |
| **Lemma 2 + test**: demonstrations make H/D informative about U, so fine-tuned agents learn to treat their own drafts as authorisation | de Haan et al. 2019 (causal confusion); Wen et al. 2020 (copycat, arXiv 2010.14876); Swamy et al. 2022 and Warrington et al. 2021 (imitation with privileged experts; cited from memory, not re-read this session) | Mechanism known in robotics and driving imitation | Not found for GUI agents. Our Stage 3 checkpoints vary the training input under matched budgets, which is what lets the claim be tested | **Moderate**, if the history-ablation experiment confirms it. Otherwise a negative result |
| **E1 measurement**: 11.7% of AndroidControl typing targets are unidentifiable from goal + history; 89/870 emails have no goal or screen source | AndroidControl-Curated 2510.18488 (wrong GT, unclear tasks); HalluClear 2604.17284 ("Privileged Zone"); iPrefBench 2610.34735 (Silent Default) | The concept of an unidentifiable target exists | A source-resolved count of typed arguments with accessibility text is not reported in any of these | **Low–moderate** (dataset finding) |
| E2 (refuted): fabrications replay training targets | – | – | Negative result: 4–15% replay against an 18.9% base rate | Report as negative |
| **Bound vs free arguments / acceptance sets** | ProvenanceGuard: "derivable parameters … and generative parameters". ECA schemas: trusted_recipient(to) | Distinction exists | Acceptance-set measure and risk weighting only | **Low** |
| **Root-Provenance Commit Gate** (A+B+G′+S) | ECA (deterministic per-predicate gate); ProvenanceGuard (per-parameter provenance); VeriSafe 2503.18492 (Horn-clause commit check); SafeActBench 2610.07753 (entity-bound evidence) | Every component exists | Applied to GUI commits with a Self class and revert routing | **Low**. Present as a baseline, not a contribution |
| **Revert dominates ask/terminate for Self–Root conflicts** | VeriGUI 2604.05477; BacktrackAgent 2505.20660; TaskVM (compensation) | Recovery actions exist | The decision-theoretic criterion (VOI(ask)=0 when a root fixes U) and the measurable disagreement with terminate-targets (Faithful-Agent, ConflictGUI) and ask-targets (MID-Bench, Navi-plus) | **Low–moderate** |
| **User-side vs world-side query routing** (Proposition 3) | Clarify-or-Verify 2609.32255 (AU→clarify, EU→verify) | Essentially the same routing | Provenance decides the side; adds revert and abstain; costs | **None to low** |
| Two-step VOI under conjunctive success (CX05) | Mitten 1960 and Garey 1973 (series-system testing); Krause & Guestrin (non-myopic VOI); classical references cited from memory | Classical | Applies only against myopic gates (Codex V as tested) | **None** |
| Write-set staleness (F′) | Frame problem; cache invalidation; TaskVM epochs | Classical | – | **None** |
| Truncated history as censoring (task 535) | Missing-not-at-random (Little & Rubin) | Classical | Concrete correction to the Stage 4 review protocol | **None** (math); useful locally |
| PVI provenance score and its dependence on training input (Candidate C) | Ethayarajh et al. 2022 (PVI); Shi et al. 2023 (context-aware decoding); ContextCite 2024 | Estimator known | The prediction that its validity depends on field-dropout training (mix50 vs step / lowlevel) | **Low–moderate** as a finding |
| AX precondition false-rejection on demonstrations (E3): 2.76% of clicks, 5.08% of typing | VeriSafe (developer predicates; FPR 1.3% on its own 300 tasks) | Precondition checking exists | Measured against 46,283 demonstrated clicks with accessibility trees | **Low** (measurement) |
| Goal-only paired counterfactual suite (10 conditions, 3,670 items) | AgentAbstain 2607.10059 (paired tasks); MID-Bench (rewritten goals); ConflictGUI; Faithful-Agent Trap; Navi-plus; LHAW 2602.10525 | Paired construction is standard | Byte-identical screenshot and history; revert-class and authorisation-withdrawal conditions; independent audit preserved | **Low** |
| Corrections to prior papers (CX09–CX14) | The papers themselves | – | Interpretation and proof-gap corrections, not contributions | Use in related work and baselines only |

## What may be claimed

1. A controlled test of whether *training input* changes reliance on self-generated evidence. This holds only after the minimum experiment, and only if it is positive.
2. A source-resolved measurement of unidentifiable typed targets in AndroidControl.
3. A provenance-typed decision rule, presented as a strong simple baseline.

## What must not be claimed

- That gating on provenance is new.
- That routing between asking and verifying is new.
- That GUI agents fabricate arguments is newly observed (MID-Bench, HalluClear).
- That abstention or recovery training is new.
- That VOI, Hoare-style, filtering or robust formulations are mathematically novel.

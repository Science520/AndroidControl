# Novelty audit: does richer training context create a context dependency in GUI agents?

Audit date 2026-11-27. Supersedes `../cross_condition/novelty_check.md` (2026-11-26) for the three hypotheses below; that file used an older H1–H5 numbering. Companion table: `related_work_matrix.csv` (one row per paper).

Hypotheses audited:

- **H1** training-induced context dependency (distinct from task-inherent need, prompt-format shift, or information recoverable elsewhere).
- **H2** richer-context training improves performance under its own input condition, not adaptability (missing / alternative / wrong / conflicting context).
- **H3** cross-condition adaptability and transfer asymmetry (limited-context-trained model can exploit extra context; rich-context-trained model cannot cope without it), and whether it generalises across datasets.

## (a) Bottom line

1. **The central question is already answered in general form outside GUI agents.** "Information Abundance Paradox" (Uzunoglu, Van Durme, Khashabi; arXiv 2608.12218, Aug 2026) LoRA-tunes Qwen3 under several train-context conditions, tests each under no / supporting / conflicting context, and names the result "context addiction". It asks nearly the same question as ours, for text QA.
2. **A full train-input × test-input matrix with adaptability metrics exists since 2023.** McKinzie et al., "On Robustness in Multimodal Learning" (arXiv 2304.04385), fine-tunes one backbone on every modality subset, evaluates on every subset on three datasets, and defines Performance (average) and Robustness (worst case) for "Missing at Test" and "Added at Test".
3. **The transfer asymmetry is already stated for mobile GUI agents.** GUIOdyssey (ICCV 2025), supplementary Table 8: step-instruction-trained model given goals scores 29.39 AMS against 75.79 for the goal-trained model; the reverse cell is 71.26 against 86.88. The authors write that high-level-trained models "exhibit significantly better transferability".
4. **"Falls below the never-had-it model" is a standard missing-modality result** (Ma et al. CVPR 2022; Sui et al. NeurIPS 2026; Chang et al. 2023; Uzunoglu et al. 2026). Sui et al. state outright that the degradation "is not only a consequence of removing input information".
5. **"Inference input dominates, training condition matters little" is stated in prose** by Hu et al. (arXiv 2606.06428): "test-time context availability is the dominant factor". No variance decomposition was found.
6. **Missing- and wrong-instruction tests on fine-tuned GUI agents exist** (Agent-ScanKit; ConflictGUI; Faithful-Agent; VeriGUI for wrong history), all on public checkpoints or with training data composition varied, none with the training input controlled.
7. **The sign of the effect is not universal.** RA-DIT, document-level NMT (Li et al. ACL 2020), Super-NaturalInstructions Table 4, π0.5, ECoT-Lite, Aguvis and GUI-Libra each report that richer training context or supervision does not hurt, or helps, when it is absent at test. A reviewer will ask what determines the sign.
8. **Not found by these searches (GUI agents):** a screenshot-only *trained* GUI policy inside a train × test matrix; seeds on such a matrix; a variance decomposition; a default-action ("wait") collapse analysis; deletion vs a literal placeholder after fine-tuning with the field; per-action recovery under substitution; missing + alternative + wrong + conflicting on the same controlled checkpoints; replication of the asymmetry on two GUI datasets under one protocol.
9. **Recommendation:** drop the general question as the headline. Claim a controlled diagnostic that *decomposes* the off-diagonal loss in GUI agents and tests whether "context addiction" carries over to instruction-conditioned agents, where the context is the task specification and the fallback is the screen, not parametric memory (section (e)).
10. **The earlier check had errors of omission and three wrong statements** (section (h)). The largest: it treated NLP and multimodal work as method lineage only and missed items 1, 2 and 4 above.

## Verification levels

- **[R]** I downloaded the arXiv HTML, converted it to text and read the cited table or passage myself. Numbers are copied from that text.
- **[R2]** A delegated reader downloaded and read the full text and returned verbatim quotes. I confirmed each quoted string by exact match against the same downloaded text, but did not re-read every number. Re-read before citing a specific cell.
- **[R-skim]** Full text downloaded; I read the abstract, section outline and a keyword scan. Enough to say what the paper is about and that no overlapping experiment was seen; not enough to cite numbers.
- **[S]** Known only through a summarising fetch or search snippet. **[M]** Metadata or a citation in another paper only.

Venue is given only when the arXiv comment field or a proceedings URL stated it; otherwise "preprint".

Our column in every comparison table (repeated for convenience):

| Dimension | Our work (as of this audit) |
|---|---|
| Training context controlled? | yes: A screenshot / B +goal+3 actions / C +step instruction, 3 seeds each, one backbone |
| Inference context controlled? | yes: 4 inputs plus removal variants |
| Cross-condition matrix? | yes: 3 × 4 |
| Missing-context intervention? | yes: delete field vs literal "none" |
| Wrong-context intervention? | planned, not run |
| Alternative-context substitution? | yes: goal+history in place of step instruction |
| Training-induced dependency quantified? | partial: asymmetry, below-baseline cell, "wait" collapse; format shift not yet separated |
| Cross-dataset replication? | planned (GUIOdyssey), not run |
| Adaptability metric? | partial: variance split, recovery ratio; no named metric |

---

## (b) Per-paper sections

### Group 1: GUI and web agents

#### 1. Agent-ScanKit [R]

- **Title.** Agent-ScanKit: Unraveling Memory and Reasoning of Multimodal Agents via Sensitivity Perturbations
- **Authors / venue.** Pengzhou Cheng et al.; preprint, arXiv 2510.00496v3 (Oct 2025). Acceptance status unknown (arXiv comment: "23 pages, 10 figures, 7 tables").
- **URL.** https://arxiv.org/abs/2510.00496
- **What it does.** Probes public fine-tuned GUI agents (the paper says 18; main tables list 9–11 at 7–8B) with visual, textual and structural perturbations on AndroidControl, AITZ, GUI-Odyssey, GUI-Act, OmniAct. Nothing is trained.
- **Overlap, with numbers.** (i) Table 3, "visual shortcut" = only the screen kept (instruction removed), "action shortcut" = only the atomic instruction kept (screen removed), per action type Scroll / Wait / Press / Complete, low-level setting, on originally-correct samples. Visual shortcut: OS-Atlas-Pro-7B 71.3 / 67.2 / 90.5 / 64.1; UI-TARS-7B-SFT 42.2 / 68.1 / 11.9 / 49.7. Action shortcut: UI-TARS-7B-SFT 37.5 / 99.2 / 85.2 / 98.5. (ii) Table 2, wrong instruction ("Click the Amazon APP") on Type/OpenApp steps, drop in Type / SR: UI-TARS-7B-SFT 70.4 / 76.0; GUI-Owl-7B 70.1 / 97.7; Aguvis-7B 3.10 / 6.60; OS-Atlas-Pro-7B 9.50 / 20.1. Token-level masking of the first word: Aguvis-7B 0.30 / 5.20. (iii) App. B.3.2: UI-TARS-7B-SFT with neither visual modality nor atomic instruction, 39.7% Type / 15.1% SR; adding vision 81.3 / 53.8.
- **Does not do.** No controlled training, so a drop cannot be attributed to the trained-with input. No screenshot-only *trained* model. No history manipulation. Structure probe omits click, type, open_app.

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | no (public checkpoints) | yes |
| Inference context controlled? | yes | yes |
| Cross-condition matrix? | no | yes (3 × 4) |
| Missing-context intervention? | yes (instruction removed; screen removed; first word masked) | yes |
| Wrong-context intervention? | yes (sentence substitution) | planned |
| Alternative-context substitution? | partial (high vs low level, figure only) | yes |
| Training-induced dependency quantified? | no | partial |
| Cross-dataset replication? | yes (5 benchmarks) | planned |
| Adaptability metric? | partial (ΔP sensitivity) | partial |

#### 2. GUIOdyssey [R]

- **Title.** GUIOdyssey: A Comprehensive Dataset for Cross-App GUI Navigation on Mobile Devices
- **Authors / venue.** Quanfeng Lu et al.; ICCV 2025 (arXiv comment). arXiv 2406.08451.
- **URL.** https://arxiv.org/abs/2406.08451
- **What it does.** Cross-app mobile dataset with episode goals (HL) and GPT-4o step instructions (LL); OdysseyAgent (Qwen-VL + history resampler).
- **Overlap, with numbers.** Supp. Sec. 10.3, Table 8 (Train-Random / Test-Random, AMS). Prompts are built "using high-level and low-level instructions separately", so the LL prompt replaces the goal.

| Test \ Train | HL | LL | HL + LL |
|---|---|---|---|
| HL | 75.79 | 29.39 | 78.96 |
| LL | 71.26 | 86.88 | 88.84 |

  Stated finding: "models trained on high-level instructions exhibit significantly better transferability across different levels of instruction granularity". Also Table 4, history ablation under HL (train = test), overall AMS: none 55.60; actions 63.44; screenshots 60.30; context summary 64.77; actions+screenshots 63.60; all 66.84.
- **Reading against our result.** This is the B-vs-C block of our matrix. LL-trained given HL falls 46 points below the HL-trained model (ours: C given goal+history 35.1 vs B 62.2). HL-trained given LL reaches 71.26 against 86.88 (ours: B given step instruction 75.4 vs C 85.4). Note the HL-trained model scores *lower* on LL input than on its own HL input (71.26 < 75.79); ours scores higher (75.4 > 62.2).
- **Does not do.** No screenshot-only condition. History never crossed with the matrix or removed at test. One metric, one split, no seeds, no per-action breakdown, no wrong instruction, no placeholder test, no separation of format shift from dependency.

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | yes (HL / LL / HL+LL) | yes |
| Inference context controlled? | yes (HL / LL) | yes |
| Cross-condition matrix? | yes (3 × 2) | yes (3 × 4) |
| Missing-context intervention? | no | yes |
| Wrong-context intervention? | no | planned |
| Alternative-context substitution? | yes (HL ↔ LL) | yes |
| Training-induced dependency quantified? | partial (asymmetry stated, not isolated) | partial |
| Cross-dataset replication? | no | planned |
| Adaptability metric? | no ("transferability", qualitative) | partial |

#### 3. AndroidControl [R]

- **Title.** On the Effects of Data Scale on UI Control Agents
- **Authors / venue.** Wei Li et al.; NeurIPS 2024 Datasets and Benchmarks (arXiv comment). arXiv 2406.03679.
- **URL.** https://arxiv.org/abs/2406.03679
- **What it does.** Dataset plus LoRA-tuned PaLM 2S on accessibility-tree text (no pixels). HL prompt = goal + action history; LL prompt = goal + step instruction + history.
- **Overlap, with numbers.** App. E.2, Table 11: trained HL → tested HL 63.6; trained LL → tested LL 83.4; trained HL+LL → 63.6 / 85.4. **Both cross cells are printed "-".** App. E.1, Tables 8–9 (one mixed-trained model), action-type accuracy HL / LL: click 88.1 / 93.3; input_text 76.0 / 84.8; navigate_back 64.9 / 93.7; open_app 93.3 / 98.5; scroll 70.9 / 90.4; wait 68.6 / 76.0; terminate 38.6 / 67.5. Table 10 argument accuracy HL / LL: click 76.2 / 85.6; input_text 75.9 / 85.7; scroll 90.6 / 91.0.
- **Does not do.** No cross cells, no instruction-free input, no history ablation, no per-action step accuracy.

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | yes (HL / LL / HL+LL) | yes |
| Inference context controlled? | yes (HL / LL) | yes |
| Cross-condition matrix? | partial (off-diagonal cells empty) | yes |
| Missing-context intervention? | no | yes |
| Wrong-context intervention? | no | planned |
| Alternative-context substitution? | partial (HL vs LL on the mixed model) | yes |
| Training-induced dependency quantified? | no | partial |
| Cross-dataset replication? | no | planned |
| Adaptability metric? | no | partial |

#### 4. ScaleTrack [R]

- **Title.** ScaleTrack: Scaling and back-tracking Automated GUI Agents
- **Authors / venue.** Jing Huang et al.; preprint, arXiv 2505.00416.
- **URL.** https://arxiv.org/abs/2505.00416
- **Overlap, with numbers.** Table 5, AndroidControl-High, format of previous actions at Train-Test (step-instruction text vs raw action), Type / Grounding / SR: Action-Action 89.2 / 75.2 / 77.4; Instruction-Instruction 88.3 / 73.7 / 76.1; Instruction-Action 81.8 / 71.6 / 66.7; Action-Instruction 82.3 / 66.2 / 68.3. "keeping the same settings for training and testing will get better performance, otherwise accuracy will decrease".
- **Why it matters.** A pure history-format mismatch costs 8–11 SR with roughly no information removed. This is the confound H1 must exclude.
- **Does not do.** No missing or wrong history; no instruction manipulation; row semantics inferred from the "Train-Test" header.

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | yes (history format) | yes |
| Inference context controlled? | yes | yes |
| Cross-condition matrix? | yes (2 × 2) | yes |
| Missing-context intervention? | no | yes |
| Wrong-context intervention? | no | planned |
| Alternative-context substitution? | yes (same content, other format) | yes |
| Training-induced dependency quantified? | partial (format dependence only) | partial |
| Cross-dataset replication? | no | planned |
| Adaptability metric? | no | partial |

#### 5. HiconAgent [R]

- **Title.** HiconAgent: History Context-aware Policy Optimization for GUI Agents
- **Authors / venue.** Xurui Zhou et al.; arXiv 2512.01763. The arXiv comment field is empty; a CVF open-access URL under `CVPR2026/supplemental/` appeared in search results, so CVPR 2026 is likely but was not confirmed on a proceedings page.
- **URL.** https://arxiv.org/abs/2512.01763
- **Overlap, with numbers.** (i) Table 6 (AndroidControl, Qwen2.5-VL-3B): history = 2 actions, SR 43.33; 2 actions + 2 screenshots, 52.29; the latter with inference-only compression (history *screenshot* tokens dropped after layer 6, action tokens kept) 47.34; HiconAgent with the same compression 52.40. (ii) Table 5: dropping from layer 1 / 3 / 6 / 12 gives SR 46.11 / 46.92 / 47.34 / 47.89 against 52.29. (iii) Sec. 6.3 and Fig. 5: when history length is sampled uniformly but gradients are computed only with the full history, "the sampling quality of the shorter histories (τ=0,1) weakens over time". That is a training-induced loss of short-history competence, reported as a figure only.
- **Does not do.** No train-history × test-history table. No instruction manipulation. No removal of action history at the input.

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | partial (history content and length sampling) | yes |
| Inference context controlled? | partial (mid-layer token drop; τ ∈ {0,1,2} rollouts) | yes |
| Cross-condition matrix? | no | yes |
| Missing-context intervention? | partial (history screenshot tokens, mid-network) | yes |
| Wrong-context intervention? | no | planned |
| Alternative-context substitution? | no | yes |
| Training-induced dependency quantified? | partial (Fig. 5 only) | partial |
| Cross-dataset replication? | partial (method on AC, AITW, Odyssey) | planned |
| Adaptability metric? | no | partial |

#### 6. ConflictGUI [R]

- **Title.** Do GUI Agents Know When Not to Act? Enabling Conflict-Aware Termination for Multimodal GUI Agents
- **Authors / venue.** Zhaoyuan Huang et al.; preprint, arXiv 2609.03438.
- **URL.** https://arxiv.org/abs/2609.03438
- **What it does.** Builds instruction-internal (C1) and instruction–GUI (C2) conflict variants of AMEX / AndroidControl / AITZ steps (2,364 feasible, 1,122 C1, 1,174 C2); expected action is terminate. Proposes activation steering.
- **Overlap, with numbers.** Table 1, vanilla, Feasible SR / C1 SR / C1 false-execution (FEX) / C2 SR / C2 FEX: UI-TARS-1.5-7B 77.61 / 5.23 / 77.01 / 5.03 / 77.23; AgentCPM-GUI 84.22 / 0.24 / 81.14 / 0.23 / 82.61; Qwen3-VL-8B 74.22 / 9.61 / 73.97 / 13.16 / 68.42. Table 11: LoRA SFT on conflict data reaches C1 88.85 / C2 48.61; Table 12: that gain does not transfer (long-horizon conflict SR 2.00).
- **Does not do.** Training input not varied. No missing context. The target behaviour is abstention, not "which source does the model follow".

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | no | yes |
| Inference context controlled? | yes | yes |
| Cross-condition matrix? | no | yes |
| Missing-context intervention? | no | yes |
| Wrong-context intervention? | yes (two conflict types, human-verified) | planned |
| Alternative-context substitution? | no | yes |
| Training-induced dependency quantified? | no | partial |
| Cross-dataset replication? | yes (3 sources + 2 external) | planned |
| Adaptability metric? | partial (FEX, conflict SR) | partial |

#### 7. Faithful Mobile GUI Agents [R]

- **Title.** Faithful Mobile GUI Agents with Guided Advantage Estimator
- **Authors / venue.** Haowen Hu et al.; preprint, arXiv 2605.01208.
- **URL.** https://arxiv.org/abs/2605.01208
- **Overlap, with numbers.** "Trap" steps made by instruction perturbation (goal shifts) and UI perturbation (occlusion, tampering) on AndroidControl and AITZ; expected action is abstention. Table 4: trained on General only, Trap SR 16.84 / General SR 67.09; Trap+General, 80.21 / 65.62. Table 14 (SR): Qwen3-VL-8B 28.30 instruction-trap / 5.10 UI-trap; Stage II 69.06 / 83.50. Table 5: AC ↔ AITZ transfer.
- **Does not do.** Varies training *data composition*, not the input fields. No missing-instruction test. No matrix over input conditions.

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | partial (with vs without perturbed samples) | yes |
| Inference context controlled? | yes (Trap vs General) | yes |
| Cross-condition matrix? | partial (2 × 2 data × subset) | yes |
| Missing-context intervention? | partial (UI evidence occluded) | yes |
| Wrong-context intervention? | yes | planned |
| Alternative-context substitution? | no | yes |
| Training-induced dependency quantified? | no | partial |
| Cross-dataset replication? | yes (AC ↔ AITZ) | planned |
| Adaptability metric? | partial (Trap SR, abstention calibration) | partial |

#### 8. Don't Act Blindly (VeriGUI) [R]

- **Title.** Don't Act Blindly: Robust GUI Automation via Action-Effect Verification and Self-Correction
- **Authors / venue.** Yuzhe Zhang et al.; ACL 2026 Main Conference (arXiv comment). arXiv 2604.05477.
- **URL.** https://arxiv.org/abs/2604.05477
- **Overlap, with numbers.** Robustness benchmark on AndroidControl-High: the history claims an action was executed but the screen is unchanged (history conflicts with screen). Loop Rate (LR, repeats the failed action) and Recovery Success Rate (RSR). Table 4, Qwen2.5-VL-3B: base LR 30.0 / RSR 35.0; + standard SFT (clean histories only) 30.4 / **29.7**; + robust SFT (30% synthetic failures) 26.5 / 45.5. Table 5 varies the clean:failure ratio (100:0, 90:10, 70:30, 50:50; RSR 29.7 / 30.3 / 45.5 / 45.4; SR 42.6 / 42.1 / 41.7 / 39.2). Table 8 gives per-action SR for nine models.
- **Why it matters.** Fine-tuning on always-correct history lowers recovery below the untuned base when history is wrong. That is a training-induced reliance on history, in an ACL paper, on our backbone and dataset.
- **Does not do.** No missing-context test; no instruction manipulation; no matrix over input fields.

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | partial (share of failure histories) | yes |
| Inference context controlled? | yes (clean vs conflicting history) | yes |
| Cross-condition matrix? | partial (4 ratios × 2 test regimes) | yes |
| Missing-context intervention? | no | yes |
| Wrong-context intervention? | yes (history contradicts screen) | planned |
| Alternative-context substitution? | no | yes |
| Training-induced dependency quantified? | partial (RSR 35.0 → 29.7 after clean SFT) | partial |
| Cross-dataset replication? | no (robustness set is AC-High only) | planned |
| Adaptability metric? | partial (LR, RSR) | partial |

#### 9. UI-S1 [R]

- **Title.** UI-S1: Advancing GUI Automation via Semi-online Reinforcement Learning
- **Authors / venue.** Zhengxi Lu et al.; preprint, arXiv 2509.11543.
- **URL.** https://arxiv.org/abs/2509.11543
- **Overlap, with numbers.** Trains with ground-truth history (SFT, offline RL) or with model-generated history (semi-online RL), then evaluates with the model's own history (SOP). Table 2, SOP progress: base 16.8; SFT 17.0; offline RL 18.3; semi-online RL only 30.6; UI-S1-7B 32.4. Statically trained agents "never learn to process their own outputs".
- **Does not do.** The manipulated variable is the *source* of history, not its presence. No instruction manipulation.

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | yes (history source) | yes |
| Inference context controlled? | yes (ground-truth vs own history) | yes |
| Cross-condition matrix? | partial | yes |
| Missing-context intervention? | no | yes |
| Wrong-context intervention? | partial (self-generated history) | planned |
| Alternative-context substitution? | no | yes |
| Training-induced dependency quantified? | partial | partial |
| Cross-dataset replication? | yes | planned |
| Adaptability metric? | no | partial |

#### 10. GUI-Libra [R]

- **Title.** GUI-Libra: Training Native GUI Agents to Reason and Act with Action-aware Supervision and Partially Verifiable RL
- **Authors / venue.** Rui Yang et al.; preprint, arXiv 2602.22190.
- **URL.** https://arxiv.org/abs/2602.22190
- **Overlap.** Sec. 6.5, "Ablations of Reasoning in Model Training and Inference": train with / without CoT × infer with / without CoT (three of four cells). AndroidWorld: GUI-Libra 25.2 with CoT in both; 12.2 without CoT in both; ASFT 13.0 → 8.7 when CoT is removed only at inference. "training with CoT consistently yields better performance than removing CoT during training, even when inference is ultimately performed without CoT". Training mixes reasoning and direct-action samples so that the model "reduces reliance on verbose intermediate reasoning".
- **Why it matters.** Counter-evidence to H2 for an output-side context, obtained with mixed-condition training.
- **Does not do.** Reasoning is generated, not an input field. No instruction or history manipulation.

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | yes (CoT in training or not; mixed) | yes |
| Inference context controlled? | yes (CoT at inference or not) | yes |
| Cross-condition matrix? | partial (3 of 4 cells) | yes |
| Missing-context intervention? | partial (reasoning suppressed) | yes |
| Wrong-context intervention? | no | planned |
| Alternative-context substitution? | no | yes |
| Training-induced dependency quantified? | no | partial |
| Cross-dataset replication? | yes | planned |
| Adaptability metric? | no | partial |

#### 11. Aguvis [R]

- **Title.** Aguvis: Unified Pure Vision Agents for Autonomous GUI Interaction
- **Authors / venue.** Yiheng Xu et al.; ICML 2025 (arXiv comment). arXiv 2412.04454.
- **URL.** https://arxiv.org/abs/2412.04454
- **Overlap, with numbers.** Table 6: training without inner monologue (which carries the step-level description): AndroidControl High 61.5 → 60.3; Low 80.5 → 69.1; ScreenSpot 84.4 → 79.3. Diagonal comparison only.
- **Does not do.** No inference-time removal; no cross cells.

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | yes (with / without inner monologue) | yes |
| Inference context controlled? | partial (High and Low both reported) | yes |
| Cross-condition matrix? | no | yes |
| Missing-context intervention? | no | yes |
| Wrong-context intervention? | no | planned |
| Alternative-context substitution? | no | yes |
| Training-induced dependency quantified? | no | partial |
| Cross-dataset replication? | yes | planned |
| Adaptability metric? | no | partial |

#### 12. OmniGUI [R]

- **Title.** OmniGUI: Benchmarking GUI Agents in Omni-Modal Smartphone Environments
- **Authors / venue.** Felix Henry et al.; preprint, arXiv 2605.18758.
- **URL.** https://arxiv.org/abs/2605.18758
- **Overlap, with numbers.** Human per-episode dependency labels (AV-Critical / Supportive / Present), then modality removal at inference on zero-shot models. Table 4, Gemini 3 Pro EM, full → image only: AV-Critical 57.9 → 48.9; AV-Present 69.0 → 68.9 (the prose says 10.5, the table −9.0). "Cross-modal interference": Gemini 2.5 Flash on AV-Present, 39.3 full vs 48.3 image-only. The system prompt is edited to match the available modalities, a removal-method control.
- **Does not do.** No training. The instruction is never removed.

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | no | yes |
| Inference context controlled? | yes | yes |
| Cross-condition matrix? | no | yes |
| Missing-context intervention? | yes (audio, video) | yes |
| Wrong-context intervention? | no | planned |
| Alternative-context substitution? | yes (text vs spoken instruction) | yes |
| Training-induced dependency quantified? | no | partial |
| Cross-dataset replication? | no | planned |
| Adaptability metric? | no | partial |

#### 13. MemU-Bench and MemGUI-Bench [R]

- **Titles.** MemU-Bench: Benchmarking GUI Agents on Long-Horizon User Interactions (Yizhou Liu et al.; preprint, arXiv 2611.00191, https://arxiv.org/abs/2611.00191). MemGUI-Bench: Benchmarking Memory of Mobile GUI Agents in Dynamic Environments (Guangyi Liu et al.; "Accepted to ACM MM 2026" per arXiv comment, arXiv 2602.06075, https://arxiv.org/abs/2602.06075). The brief's "MemU-Bench" matches the first exactly; the second is the similarly named memory benchmark.
- **Overlap, with numbers.** MemU-Bench: vague instructions whose missing detail sits in long user history. Without history, GPT-5.5 SPL 15.7%, the strongest end-to-end GUI agent 3.4%; given explicit instructions the same agents do far better (gap 55.1% for MAI-UI-8B): "End-to-end agents execute well but cannot use history". MemGUI-Bench Table 3: removing the memory component at inference, M3A SR 32.5 → 2.5, Agent-S2 27.5 → 5.0.
- **Does not do.** Inference-time only; agents are public systems; no training variation.

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | no | yes |
| Inference context controlled? | yes (history / memory present or not; vague vs explicit instruction) | yes |
| Cross-condition matrix? | no | yes |
| Missing-context intervention? | yes | yes |
| Wrong-context intervention? | no | planned |
| Alternative-context substitution? | partial (explicit instruction in place of history, MemU-Bench) | yes |
| Training-induced dependency quantified? | no | partial |
| Cross-dataset replication? | no | planned |
| Adaptability metric? | partial (SPL, IRR) | partial |

#### 14. Weasel [R]

- **Title.** Weasel: Out-of-Domain Generalization for Web Agents via Importance-Diversity Data Selection
- **Authors / venue.** Fatemeh Pesaran Zadeh et al.; ICML 2026 (arXiv comment). arXiv 2605.20291. It is a *web*-agent paper on trajectory selection.
- **URL.** https://arxiv.org/abs/2605.20291
- **Overlap, with numbers.** "Target-centered pruning" trains on an accessibility tree cut to a window around the gold target (an oracle-localised observation) and tests on the full tree. Table 3 (10K AgentTrek steps, WebArena-Lite SR): original 10.3; target-centered 10.9. On NNetNav, full 52K steps 10.9 vs pruned 52K 5.5. So training on a more informative observation is harmless on one corpus and harmful on another.
- **Does not do.** No instruction or history manipulation; test input is fixed; the paper does not discuss the mismatch.

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | yes (pruned vs full observation) | yes |
| Inference context controlled? | no (always full) | yes |
| Cross-condition matrix? | no | yes |
| Missing-context intervention? | no | yes |
| Wrong-context intervention? | no | planned |
| Alternative-context substitution? | no | yes |
| Training-induced dependency quantified? | no | partial |
| Cross-dataset replication? | yes (2 corpora, 3 benchmarks) | planned |
| Adaptability metric? | no | partial |

#### 15. Android in the Zoo (AitZ) [R]

- **Title.** Android in the Zoo: Chain-of-Action-Thought for GUI Agents
- **Authors / venue.** Jiwen Zhang et al.; Findings of EMNLP 2024 (per the earlier check); arXiv 2403.02713. https://arxiv.org/abs/2403.02713
- **Overlap, with numbers.** Table 6: Auto-UI fine-tuned with extra inputs (screen description, previous action result) and outputs, per action type. Baseline → + previous action result: SCROLL 74.88 → 78.54; CLICK match 12.72 → 29.39; TYPE match 67.80 → 79.40; PRESS 49.09 → 55.35; STOP 60.12 → 79.17. Each row is separately trained and tested under its own input (diagonal).
- **Does not do.** No cross cells; no removal at test.

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | yes (added input fields) | yes |
| Inference context controlled? | no (tied to training) | yes |
| Cross-condition matrix? | no (diagonal only) | yes |
| Missing-context intervention? | no | yes |
| Wrong-context intervention? | no | planned |
| Alternative-context substitution? | no | yes |
| Training-induced dependency quantified? | no | partial |
| Cross-dataset replication? | no | planned |
| Adaptability metric? | no | partial |

#### 16. Named papers with no overlapping experiment found

One table for the remaining named GUI papers. Each was downloaded; level as marked.

| Paper | Level | What it is | Nearest thing to our design |
|---|---|---|---|
| UI-TARS (Qin et al., arXiv 2501.12326, preprint) | R-skim | Native agent, 50B-token training | "we also involve the vanilla action traces (without thought) during training" (mixed-condition training, no ablation of it) |
| OS-Atlas (Wu et al., arXiv 2410.23218, preprint) | R-skim | Grounding pre-training + unified action space | Defines AndroidControl-Low as "both low-level and high-level instructions"; no input ablation |
| ShowUI (Lin et al., arXiv 2411.17465, "Technical Report") | R (one table) | Token selection, interleaved streaming | Token selection applied in training only vs also at test: ScreenSpot 70.4 vs 64.9 (a train/test visual-input mismatch). Action-only history variant trained separately (diagonal) |
| AmbiBench (Sun et al., arXiv 2602.11750, preprint) | R-skim | 240 tasks at four instruction-clarity levels (Detailed / Standard / Incomplete / Ambiguous), public agents | Inference-time instruction completeness; no training |
| Naive Visual Memory is Not Enough (Choi et al., arXiv 2606.14106, ICML 2026 workshop) | R | Retrieved visual memory on OSWorld with GPT-5.4-mini | Adding full-image memory raises hidden-operation blindness 67.1 → 78.8 and grounding error 27.5 → 36.1; inference only |
| RealGUINoise (Wu et al., arXiv 2609.38184, "Submitted to ACL Rolling Review (August 2026)") | R-skim | 42 interface-noise types, interactive | Interface noise only; instruction and history untouched |
| GUI-PRISM (Liu et al., arXiv 2611.32097, preprint) | R (ablation) | Hybrid action decoder | Its "MLP 11.6 / 26.6" is an action-head ablation with a frozen backbone, not an instruction-free baseline |
| PACT (Cai et al., arXiv 2611.22591, preprint) | R-skim | Plan–action consistency RL | None |
| Masked Trajectory Prediction, MaP (Zhang et al., arXiv 2609.25769, "Accepted to EMNLP 2026") | R | Masks 80% of reasoning / action components as prediction targets | Claims the agent learns "even in the absence of partial contextual information"; no missing-input evaluation. Mask ratio 1.0 degrades |
| Falcon-UI (Shen et al., arXiv 2412.09362, preprint) | R-skim | Instruction-free pre-training, then instruction fine-tuning | Instruction-free data used as a stage, not as a control |
| History-Aware Reasoning (Wang et al., arXiv 2511.09127; AAAI per search listing) | R-skim | Claims native agents are "history-agnostic" in their reasoning | Qualitative; no removal experiment seen |
| MobiAgent (arXiv 2509.00531, preprint) | R-skim | Mobile agent framework | One sentence: partial-history samples added so the model does not overfit "to specific history patterns"; no ablation |

| Dimension | These twelve papers | Our work |
|---|---|---|
| Training context controlled? | no (ShowUI, MaP, Falcon-UI: partial) | yes |
| Inference context controlled? | AmbiBench, Naive Visual Memory, ShowUI: yes; others no | yes |
| Cross-condition matrix? | no | yes |
| Missing-context intervention? | AmbiBench partial; others no | yes |
| Wrong-context intervention? | no (RealGUINoise perturbs the interface) | planned |
| Alternative-context substitution? | no | yes |
| Training-induced dependency quantified? | no | partial |
| Cross-dataset replication? | n/a | planned |
| Adaptability metric? | no | partial |

### Group 2: NLP / LLM

#### 17. Information Abundance Paradox [R]

- **Title.** Information Abundance Paradox: Long-Context Training Undermines Parametric Knowledge
- **Authors / venue.** Arda Uzunoglu, Benjamin Van Durme, Daniel Khashabi; preprint, arXiv 2608.12218v2 (12 Aug 2026).
- **URL.** https://arxiv.org/abs/2608.12218
- **What it does.** LoRA-tunes Qwen3 0.6B–14B on four MMLU-Pro domains with train context ∈ {no context, k = 0, 4, 8 target-domain documents of 8}; tests each under no / supporting / conflicting context. Adds a theory section, gradient-allocation and attention analyses. Names the behaviour "context addiction".
- **Overlap, with numbers (Table 16, domain average).** Qwen3-4B, columns No-SFT / trained no-context / k=0 / k=4 / k=8. Test no context: 50.0 / 55.8 / 54.4 / 51.4 / **49.1**. Test supporting: 82.2 / 81.3 / 81.2 / 87.6 / 87.8. Test conflicting: 34.6 / 40.0 / 39.0 / 22.2 / 22.3. Qwen3-0.6B no-context test: 32.3 (no-context-trained) vs 23.2 (k=8). So the context-trained model falls below both the never-had-it model and the untuned base, and is more easily misled.
- **Quote.** "more task-relevant train-time context improves performance with supporting context, but reduces robustness when context is absent or misleading at test time".
- **Does not do.** Text multiple-choice QA; the fallback is parametric knowledge. Losses are 2–9 points, not a collapse. No placeholder-vs-deletion comparison, no default-answer analysis, no variance decomposition, no swap between context types, no agent, no vision.

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | yes (4 conditions, 5 model sizes, 4 domains) | yes |
| Inference context controlled? | yes (none / supporting / conflicting) | yes |
| Cross-condition matrix? | yes (5 × 3 including the untuned base) | yes |
| Missing-context intervention? | yes | yes |
| Wrong-context intervention? | yes (conflicting documents) | planned |
| Alternative-context substitution? | partial (other-domain documents, training side only) | yes |
| Training-induced dependency quantified? | yes (graded in k; gradient and attention evidence) | partial |
| Cross-dataset replication? | partial (4 domains, plus synthetic tasks and pretraining) | planned |
| Adaptability metric? | partial (supporting − conflicting gap) | partial |

#### 18. Instruction Tuning with and without Context [R for quoted passages; figure numbers not readable]

- **Title.** Instruction Tuning with and without Context: Behavioral Shifts and Downstream Impact
- **Authors / venue.** Hyunji Lee, Seunghyun Yoon, Yunjae Won, Hanseok Oh, et al.; EACL 2026 long papers per the delegated reader's check of the ACL Anthology page (2026.eacl-long.320); arXiv 2506.15480.
- **URL.** https://arxiv.org/abs/2506.15480
- **Overlap.** Ctx-LLM (tuned on context-augmented data) vs NoCtx-LLM, three backbones, full fine-tuning plus a LoRA replication, evaluated with and without context and with counterfactual context; share of context-augmented data swept 0–100%; carried into a VLM. "we observe that Ctx-LLM performs less effectively than NoCtx-LLM (Figure 2)" when no context is given. With context, 11-dataset average NoCtx vs Ctx [R2]: 52.9 vs 59.2 (Llama2), 60.2 vs 66.5 (Qwen2.5). Routing between the two models beats one mixed model (56.7 vs 55.6) [R2].
- **Does not do.** The no-context degradation is described as slight and exists only as a figure. No placeholder test, no collapse analysis, no agent.

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | yes | yes |
| Inference context controlled? | yes | yes |
| Cross-condition matrix? | yes (2 × 2, and 4 × 4 with counterfactual) | yes |
| Missing-context intervention? | yes | yes |
| Wrong-context intervention? | partial (counterfactual context) | planned |
| Alternative-context substitution? | no | yes |
| Training-induced dependency quantified? | partial | partial |
| Cross-dataset replication? | yes (11 datasets, 3 backbones) | planned |
| Adaptability metric? | no | partial |

#### 19. Super-NaturalInstructions, Table 4 [R2]

- **Title.** Super-NaturalInstructions: Generalization via Declarative Instructions on 1600+ NLP Tasks
- **Authors / venue.** Yizhong Wang, Swaroop Mishra, et al.; EMNLP 2022 (arXiv comment). arXiv 2204.07705. https://arxiv.org/abs/2204.07705
- **Overlap.** Sec. 7.2: T5-3B tuned under 10 input encodings (task ID; definition; k positive examples; combinations) and each evaluated under all 10: a 10 × 10 train-encoding × test-encoding ROUGE-L matrix. Cells reported by the delegated reader from the figure PDF in the arXiv source (the table is an image in the HTML): Def+Pos(2)-trained tested on Def 42.1 vs Def-trained 45.0; Def-trained on Def+Pos(2) 46.4; Pos(2)-trained on Def 22.4.
- **Quote (confirmed).** "models trained on encodings that contain both definition and examples are surprisingly robust across different encoding variations".
- **Why it matters.** The train × test input matrix as a design is not new in NLP. Its conclusion is the opposite of ours: rich training is the robust one.
- **Does not do.** No dependency framing, no wrong context, one dataset.

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | yes (10 encodings) | yes |
| Inference context controlled? | yes (10 encodings) | yes |
| Cross-condition matrix? | yes (10 × 10) | yes |
| Missing-context intervention? | yes (field removed) | yes |
| Wrong-context intervention? | no | planned |
| Alternative-context substitution? | yes (definition ↔ examples) | yes |
| Training-induced dependency quantified? | partial (readable from off-diagonals) | partial |
| Cross-dataset replication? | no | planned |
| Adaptability metric? | partial (row average) | partial |

#### 20. RL Elicits Contextual Learning of Unseen Language Translation [R]

- **Title.** Reinforcement Learning Elicits Contextual Learning of Unseen Language Translation
- **Authors / venue.** Hu, Šnajdr, Chen, et al.; preprint, arXiv 2606.06428 (Jun 2026). https://arxiv.org/abs/2606.06428
- **Overlap, with numbers.** Sec. 4.3 and Fig. 1, a 2 × 2 train/test context mismatch (dictionary, parallel sentences, grammar in the prompt). En→Kalamang chrF: full/full 0.35; no/full 0.28; full/no 0.17. "test-time context availability is the dominant factor: even a model trained with RL that never saw retrieval during training can exploit it at inference".
- **Why it matters.** Pre-empts the wording of our finding (i) and the first leg of the asymmetry. By the delegated reader's cross-table comparison, full/no ≈ no/no here, i.e. no drop below the never-had-it model.
- **Does not do.** One paragraph, one model, RL only; no wrong context, no variance decomposition.

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | yes | yes |
| Inference context controlled? | yes | yes |
| Cross-condition matrix? | yes (2 × 2) | yes |
| Missing-context intervention? | yes | yes |
| Wrong-context intervention? | no | planned |
| Alternative-context substitution? | no | yes |
| Training-induced dependency quantified? | partial (finds none) | partial |
| Cross-dataset replication? | partial (several languages) | planned |
| Adaptability metric? | no | partial |

#### 21. Other NLP papers with a train × test context design [R2]

| Paper | Venue as stated | Design and key numbers | Sign |
|---|---|---|---|
| Lyu et al., "Keeping LLMs Aligned After Fine-tuning: The Crucial Role of Prompt Templates", arXiv 2402.18540 | NeurIPS 2024 | 5 × 5 train-template × test-template (GSM8K): diagonals 32.98–33.99; mismatched cells as low as 6.06, below the untuned 15.31 | Format mismatch alone can cost > 25 points |
| Yoran et al., "Making Retrieval-Augmented Language Models Robust to Irrelevant Context", arXiv 2310.01558 | preprint per comment (commonly cited as ICLR 2024) | Tuned without retrieval / with top-1 / with mixed relevant+irrelevant. NQ: no-retrieval-trained 34.1 alone, 42.8 given top-1. 2WikiMQA: relevant-only-trained with random context 37.5 vs 42.2 for never-had-it without context | Supports both asymmetry legs for irrelevant context; the missing-context cell for context-trained models is "n/a" |
| Lin et al., "RA-DIT", arXiv 2310.01352 | ICLR 2024 | {base, tuned without retrieval, tuned with retrieval} × {0, 1, 3, 10 chunks}: without retrieval 24.9 vs 29.0 (0-shot), 46.2 vs 45.4 (5-shot) | **No dependency**; inference context moves scores ~20 points, training 1–4 |
| Zhang et al., "RAFT", arXiv 2403.10131 | preprint | Tuned without documents, then given documents: worse in 4 of 5 domains (e.g. HuggingFace 61.06 → 42.59) | **Opposite of our first leg** |
| Li et al., "Does Multi-Encoder Help? A Case Study on Context-Aware NMT", arXiv 2005.03393 | ACL 2020 | Trained with true / random / fixed context, context encoder switched off at inference: BLEU 31.0 → 31.0, 30.7 → 31.1 | **No dependency** |
| Fernandes et al., "Measuring and Increasing Context Usage in Context-Aware MT", arXiv 2105.03482 | ACL 2021 | CXMI: information gain of one model with vs without context; CoWord dropout raises it | A context-usage metric and a dropout fix |
| Goyal et al., "Context-Parametric Inversion", arXiv 2410.10796 | ICLR 2025 Oral | Counterfactual-context accuracy rises then falls over instruction tuning (Llama2-7B 30% → 60% → ~35%) | Fine-tuning *erodes* context reliance over time |
| Li et al., KAFT, arXiv 2211.05110; Longpre et al., arXiv 2109.05052 | preprint; EMNLP 2021 | Context quality in training sets reliance at test: "Training with gold passages reduces memorization, as the model is conditioned to expect the answer to always present in the passage" | Supports H1 |
| Hewitt et al., "Instruction Following without Instruction Tuning", arXiv 2409.14254 | preprint | Tuned on responses only, then given instructions: wins 43.3% of pairwise comparisons against instruction-tuned models | Supports our first leg |
| Longpre et al., "The Flan Collection", arXiv 2301.13688 | preprint | Trained without few-shot templates, tested with exemplars: MMLU 47.3 → 38.7; mixed training fixes both | Opposite of our first leg; mixing as fix |
| Kung and Peng, "Do Models Really Learn to Follow Instructions?", arXiv 2305.11383 | ACL 2023 | Trained with original / simplified / empty definitions and delusive examples; similar scores | Models may not use the context at all |
| O'Connor and Andreas, "What Context Features Can Transformer Language Models Use?", arXiv 2106.08367 | ACL 2021 | Train+eval ablation vs eval-only ablation, to "clearly distinguish accuracy decreases that result from loss of information and decreases that result from out-of-distribution inputs" | The control H1 needs |
| Kobayashi et al., arXiv 2512.00479 ("under review"); Zhao et al., "Calibrate Before Use", arXiv 2102.09690 (ICML 2021) | as stated | Dropping a missing value vs writing "Not measured" changes Qwen3 predictions (4B log-loss, 50-shot: 0.836 vs 0.602); "N/A", "[MASK]" and empty string are not equivalent content-free inputs | Placeholder ≠ omission at inference, no fine-tuning |

| Dimension | This group | Our work |
|---|---|---|
| Training context controlled? | yes (all but Kobayashi, Zhao) | yes |
| Inference context controlled? | yes | yes |
| Cross-condition matrix? | Lyu, RA-DIT, Li: yes; Yoran, RAFT, Flan, Kung: partial | yes |
| Missing-context intervention? | RA-DIT, Li, Flan, Kung, O'Connor, Kobayashi: yes | yes |
| Wrong-context intervention? | Yoran, Goyal, KAFT, Longpre, Kung: yes | planned |
| Alternative-context substitution? | Lyu: yes; others no or partial | yes |
| Training-induced dependency quantified? | Goyal, Li: yes; others partial | partial |
| Cross-dataset replication? | mostly yes | planned |
| Adaptability metric? | Fernandes (CXMI), KAFT (controllability), Longpre (memorization ratio): partial | partial |

### Group 3: multimodal learning

#### 22. On Robustness in Multimodal Learning [R]

- **Title.** On Robustness in Multimodal Learning
- **Authors / venue.** Brandon McKinzie, Joseph Cheng, Vaishaal Shankar, Yinfei Yang, Jonathon Shlens, Alexander Toshev; arXiv 2304.04385. The arXiv comment field is empty; a later paper cites it as ICML 2023 under a different title (not checked on PMLR).
- **URL.** https://arxiv.org/abs/2304.04385
- **What it does.** Fine-tunes one pretrained multimodal backbone on every subset of modalities, evaluates every checkpoint on every subset, on AudioSet (7 × 7), Kinetics-400 (3 × 3) and ImageNet-Captions (3 × 3). Defines Performance P (mean over test sets) and Robustness R (worst case), stratified into "Missing at Test", "Added at Test" and "Transferability". Proposes self-distillation and WiseFT as fixes.
- **Overlap, with numbers (contrastive fine-tune).** ImageNet-Captions, Table 11: train I → test I 84.61, test IT 89.06; train T → test T 82.91, test IT 87.14; train IT → test I **70.54**, test T **79.38**, test IT 93.9. Kinetics-400, Table 10: train V → V 67.1, AV 67.0; train A → A 27.5, AV 28.6; train AV → V **47.0**, A **11.1**, AV 70.5. So unimodal-trained models keep or gain with an added input; the jointly trained model falls 3.5–20 points below the never-had-it model when one is removed (14.1 and 3.5 on ImageNet-Captions; 20.1 and 16.4 on Kinetics-400).
- **Quote.** "additional modalities during evaluation tend to only improve results".
- **Does not do.** Encoder classifiers, sensory modalities. No textual task context, no generative agent, no wrong input, no comparison of ways to encode absence, no output-collapse analysis.

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | yes (all modality subsets) | yes |
| Inference context controlled? | yes (all subsets) | yes |
| Cross-condition matrix? | yes (complete, 3 datasets) | yes |
| Missing-context intervention? | yes | yes |
| Wrong-context intervention? | no | planned |
| Alternative-context substitution? | partial (disjoint-modality "Transferability") | yes |
| Training-induced dependency quantified? | partial | partial |
| Cross-dataset replication? | yes | planned |
| Adaptability metric? | yes (P and R, stratified) | partial |

#### 23. Do More Modalities Always Help? [R]

- **Title.** Do More Modalities Always Help? A Geometric Perspective on Missing-Modality Robustness
- **Authors / venue.** Sui, Tan, Zhang, Khan, Hu, Chen; "NeurIPS 2026 Main Conference" (arXiv comment). arXiv 2610.04792. https://arxiv.org/abs/2610.04792
- **Overlap.** Three regimes: TI-TI, T-T, and TI-T (trained with text+image, tested text only), over 27 architecture–dataset settings including BLIP-2. "In 26 of the 27 settings, we observe TI-TI > T-T > TI-T". Mean missing-modality gap 4.74 F1, range 0.08–20.29; subspace rotation in interaction layers correlates with the gap at r = 0.91. Example [R2]: SNLI-VE cross-attention 86.64 / 81.85 / 66.35.
- **Quote.** "degradation is not only a consequence of removing input information, but is also associated with internal cross-modal dependencies formed during multimodal training". This is H1, stated and quantified.
- **Does not do.** No T-TI cell, so no asymmetry. Binary classification; the paper says free-form generation is out of scope. Notes that absence "can be implemented as a masking token, zeroed feature stream, or learned null embedding" without comparing them.

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | yes | yes |
| Inference context controlled? | yes | yes |
| Cross-condition matrix? | partial (3 of 4 cells) | yes |
| Missing-context intervention? | yes | yes |
| Wrong-context intervention? | no | planned |
| Alternative-context substitution? | no | yes |
| Training-induced dependency quantified? | yes (Δ_uni, geometric correlate) | partial |
| Cross-dataset replication? | yes | planned |
| Adaptability metric? | partial (Δ_miss, Δ_uni) | partial |

#### 24. Other multimodal papers [R2]

| Paper | Venue as stated | Finding relevant to us |
|---|---|---|
| Ma et al., "Are Multimodal Transformers Robust to Missing Modality?", arXiv 2204.05454 | CVPR 2022 | ViLT trained on both, 30% text at test: MM-IMDb 31.2 vs 35.0 image-only-trained; Food-101 65.9 vs 71.5; Hateful Memes 60.2 vs 56.3 (no fall-below where no modality dominates). "the multimodal performance is even worse than the unimodal one" |
| Chang et al., "On Robustness to Missing Video for Audiovisual Speech Recognition", arXiv 2312.10088 | preprint | Formal definition: robust iff "additional video information at either training or test time can only help, and not hurt". Vanilla AV model with video dropped is worse than the audio-only baseline (35.51 vs 33.54 WER); utterance-level dropout fixes it in some architectures only. Notes the drop can occur "if only for the trivial reason" of out-of-distribution input |
| Dai et al., "A Study of Dropout-Induced Modality Bias...", arXiv 2403.04245 | CVPR 2024 | Train dropout rate × test missing rate matrix. No-dropout AVSR without video 26.65 CER vs 25.13 audio-only; dropout buys robustness by making the model unimodal |
| Ramazanova et al., "Exploring Missing Modality in Multimodal Egocentric Datasets", arXiv 2401.11470 | preprint | Encoding of absence at test: unimodal / zeros / skip tokens / learned token = Epic-Sounds 41.4 / 19.5 / 25.0 / 40.7; Epic-Kitchens 40.0 / 29.5 / 20.0 / 45.3. Which removal method is better flips by dataset |
| Woo et al., arXiv 2211.13916 (AAAI 2023); Reza et al., arXiv 2310.03986 (TPAMI) | as stated | All-modality-trained vs dedicated models under a missing modality (e.g. NYUDv2 depth-only 5.26 vs 33.49 mIoU); per-class analysis in Reza et al. |
| Kim et al., "Bridging the Missing-Modality Gap", arXiv 2605.12517 | ICLR 2026 workshop | LLaVA-1.5 without an image is worse than its own language backbone (39.77 vs 53.87); filling the image slot with zeros or blanks does not help |
| Wu et al. (arXiv 2202.05306), Huang et al. (2203.12221), Peng et al. (2203.15332, CVPR 2022), Du et al. (2305.01233), Pezeshki et al. (2011.09468, NeurIPS 2021) | as stated | Greedy learning / modality competition / gradient starvation: joint training under-trains the encoder of the weaker input (e.g. u(depth\|RGB) = 0.63 vs u(RGB\|depth) = 0.01). The standard explanation for why a near-sufficient input starves learning from the screenshot |
| Neverova et al. ModDrop (1501.00102); Liu et al. Sensor Dropout (1705.10422, CoRL 2017); AV-HuBERT (2201.02184, ICLR 2022); Hazarika et al. (2205.15465, NAACL 2022) | as stated | Input dropout as the fix; cost on the full-input condition is setting-dependent |
| Wang et al., "Words Speak Louder?", arXiv 2611.20349 (preprint); Deng et al., "Words or Vision", arXiv 2503.02199 (CVPR 2025) | as stated | Conflicting text overrides vision in LoRA-tuned and off-the-shelf VLMs; Text Preference Ratio metric |

| Dimension | This group | Our work |
|---|---|---|
| Training context controlled? | yes (Kim, Deng: no) | yes |
| Inference context controlled? | yes | yes |
| Cross-condition matrix? | Dai: yes; others partial | yes |
| Missing-context intervention? | yes | yes |
| Wrong-context intervention? | Wang, Deng: yes; others no | planned |
| Alternative-context substitution? | no (Kim: caption for image) | yes |
| Training-induced dependency quantified? | Chang, Dai, competition cluster: yes; others partial | partial |
| Cross-dataset replication? | mostly yes | planned |
| Adaptability metric? | Chang (formal definition), Deng (TPR), Wu (utilization rate): partial | partial |

### Group 4: robotics (VLA) and vision-language navigation

#### 25. ULN [R]

- **Title.** ULN: Towards Underspecified Vision-and-Language Navigation
- **Authors / venue.** Weixi Feng, Tsu-Jui Fu, Yujie Lu, William Yang Wang; EMNLP 2022 (arXiv comment). arXiv 2210.10020. https://arxiv.org/abs/2210.10020
- **Overlap, with numbers (Table 3, SR, R2R val-unseen full instructions / R2R-ULN goal-only L3).** VLN-BERT trained on R2R (full): 61.4 / 32.7; on R2R-last (goal sentence only): 53.8 / 36.5; on both: 59.2 / 35.7. HAMT: 66.2 / 35.1; 57.1 / 37.6; 63.8 / 36.3.
- **Reading.** Both legs of our asymmetry in mild form, in an NLP venue, four years ago: the goal-trained agent gains 17–20 points from detail it never trained on, and the detail-trained agent falls 2.5–3.8 points below the never-had-it agent when detail is removed. "Table 3 shows that training on a single granularity inevitably degrades the agent's performance on the other level."
- **Does not do.** No observation-only condition, no fully missing or wrong instruction, no action-distribution analysis, asymmetry not named or measured.

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | yes (3 training sets, 2 backbones) | yes |
| Inference context controlled? | yes (full vs goal-only, human-rewritten) | yes |
| Cross-condition matrix? | yes (3 × 2) | yes |
| Missing-context intervention? | partial (detail removed, goal kept) | yes |
| Wrong-context intervention? | no | planned |
| Alternative-context substitution? | partial | yes |
| Training-induced dependency quantified? | partial | partial |
| Cross-dataset replication? | partial | planned |
| Adaptability metric? | partial (balanced performance as stated goal) | partial |

#### 26. VLA Policies Do Not Know When Not to Act [R for the default-task passage; tables R2]

- **Title.** VLA Policies Do Not Know When Not to Act: Unintended Task Execution and Start Suppression
- **Authors / venue.** Minsu Jang, Jae-Woo Choi, Youngwoo Yoon, Dohyung Kim; preprint, arXiv 2610.41609 (Oct 2026). https://arxiv.org/abs/2610.41609
- **Overlap.** Empty, neutral, nonsense, other-task and impossible instructions on six fine-tuned checkpoints (LIBERO-Goal). "Without an instruction, the checkpoints differ in which task they execute in the same scene, and each concentrates on one or two tasks": the robotics counterpart of our "wait" collapse. Removal style (empty vs placeholder vs nonsense) gives near-identical completion [R2], which is evidence against our finding (iii) generalising. A controlled fine-tune with 15% instruction replacement removes unintended execution at no cost to normal success (95.0 / 91.5 / 94.0 vs 92.5) [R2].
- **Does not do.** No model trained without instructions; no richer-vs-poorer context conditions.

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | partial (one factor) | yes |
| Inference context controlled? | yes | yes |
| Cross-condition matrix? | partial (2 training × ~6 test) | yes |
| Missing-context intervention? | yes (three removal styles) | yes |
| Wrong-context intervention? | yes | planned |
| Alternative-context substitution? | yes (paraphrase, other task) | yes |
| Training-induced dependency quantified? | partial | partial |
| Cross-dataset replication? | no | planned |
| Adaptability metric? | no | partial |

#### 27. LangForce [R]

- **Title.** LangForce: Bayesian Decomposition of Vision Language Action Models via Latent Action Queries
- **Authors / venue.** Shijie Lian et al.; ICML 2026 (arXiv comment). arXiv 2601.15197. https://arxiv.org/abs/2601.15197
- **Overlap, with numbers.** Sec. 2: a model trained and tested with vision only vs the language-conditioned baseline. RoboCasa 44.6% vs 47.8%. LIBERO Spatial 90.2 vs 97.8; Object 99.6 vs 98.8; Long 86.0 vs 92.0; Goal **9.8 vs 97.4**. The gap exists only where the scene does not determine the task.
- **Why it matters.** This is the task-inherent-need control that H1 must apply. The counterpart of our condition A, diagonal cell only.
- **Does not do.** The vision-only model is never given language; no wrong instruction.

| Dimension | Prior work | Our work |
|---|---|---|
| Training context controlled? | yes (2 conditions) | yes |
| Inference context controlled? | no (tied to training) | yes |
| Cross-condition matrix? | no (diagonal) | yes |
| Missing-context intervention? | yes (in training and test together) | yes |
| Wrong-context intervention? | no | planned |
| Alternative-context substitution? | no | yes |
| Training-induced dependency quantified? | no | partial |
| Cross-dataset replication? | yes | planned |
| Adaptability metric? | no | partial |

#### 28. Other VLA / VLN / imitation-learning papers [R2]

| Paper | Venue as stated | Finding relevant to us |
|---|---|---|
| Fang et al., "When Vision Overrides Language" (LIBERO-CF), arXiv 2602.17659 | "Accepted to CoRL 2026 (Spotlight)" | Language removed at test, V+L vs V-only average: OpenVLA-OFT 97.1 → 69.1; π0 94.2 → 18.5; π0.5 96.9 → 51.7. Counterfactual instructions: OpenVLA-OFT 0.4% success. Fine-tuning with random language dropout "weakens its conditioning". Removal is an empty string for one backbone and dropped tokens for others, never compared |
| Grant et al., "Not All Features Are Created Equal", arXiv 2603.19233 | "NeurIPS 2026 Poster" | Null and wrong prompts on six VLAs. X-VLA libero_goal 94.0 → 10.0 under a **null** prompt (4–10 under wrong object). "All models encode the prompt and use it only when they cannot determine the goal from the scene." |
| Physical Intelligence, π0.5, arXiv 2504.16054 | preprint | Trained with subtask context, run without it ("implicit HL") beats never trained with it: "a significant portion of that benefit is already obtained simply by including subtask prediction data in the training mixture". **Counter-evidence to H2** (subtask is a co-trained target) |
| Chen et al., ECoT-Lite, arXiv 2505.08243 | preprint | Reasoning as dropped-out input context improves the policy "even when reasonings are absent at test time". **Counter-evidence to H2** (always with dropout) |
| Shah et al., MUTEX, arXiv 2309.14320 | CoRL 2023 | One policy trained on six task-specification forms beats single-form specialists on their own form (text goal 50.1 vs 41.7). Specialists never tested off-form |
| Octo, arXiv 2405.12213 | preprint | Language / goal-image dropout so either can be absent; no no-dropout comparison |
| Zhu et al., BabyWalk, arXiv 2005.04625 | ACL 2020 | Train-dataset × eval-dataset table over instruction length; "trained on r2r adapts to r4r better than the agent trained in the reverse direction" |
| de Haan et al., arXiv 1905.11979 (NeurIPS 2019); Wen et al., arXiv 2010.14876 (NeurIPS 2020) | as stated | Causal confusion and copycat: "access to more information leads to worse generalization performance in the presence of distributional shift"; history policies repeat the previous action |
| Huang et al., arXiv 2604.23121; Zhang and Bisk, arXiv 2606.23641 | preprints | Attribute "instruction blindness" to the fine-tuning recipe (regulariser, SAM, LoRA, learning rate) with data fixed |
| LIBERO-Plus (2510.13626), LIBERO-PRO (2510.03827), LangGap (2603.00592) | preprints | Blank, gibberish and swapped instructions; policies mostly ignore language |
| Thomason et al. (1811.00613, NAACL 2019); Hu et al. (1906.00347, ACL 2019); ALFRED (1912.01734, CVPR 2020); CVDN (1907.04957, CoRL 2019); Zhu et al. "Diagnosing VLN" (2103.16561, NAACL 2022) | as stated | Unimodal / partial-input baselines, each trained and tested in its own condition (diagonal). Zhu et al. mask or replace instruction tokens at test with matched random-mask controls |
| Suh et al., "Blackout vs. Freeze", arXiv 2609.39145 | preprint | Two ways of removing a camera (black vs frozen frame) give different failure modes; with / without proprioception training changes blackout success 23.3 → 12.7 |

| Dimension | This group | Our work |
|---|---|---|
| Training context controlled? | π0.5, ECoT-Lite, MUTEX, BabyWalk, de Haan, Wen, classic VLN: yes; others no or partial | yes |
| Inference context controlled? | yes except diagonal-only designs | yes |
| Cross-condition matrix? | BabyWalk: yes; π0.5, ECoT-Lite, MUTEX: partial; others no | yes |
| Missing-context intervention? | LIBERO-CF, Grant, LIBERO-Plus / PRO, π0.5, ECoT-Lite: yes | yes |
| Wrong-context intervention? | LIBERO-CF, Grant, LangGap, Lock-in, Flatness, Zhu: yes | planned |
| Alternative-context substitution? | LIBERO-CF, MUTEX: yes | yes |
| Training-induced dependency quantified? | de Haan, Wen: yes; Lock-in, Flatness: partial | partial |
| Cross-dataset replication? | mostly suites of one benchmark | planned |
| Adaptability metric? | no (LIBERO-CF: faithful vs biased grounding) | partial |

---

## (c) Verdict per hypothesis

**H1, training-induced context dependency: already established in general form; partly established for GUI agents.**

- General form: Uzunoglu et al. 2026 (graded in the amount of informative training context; below both never-had-it and untuned base; gradient and attention mechanism); Sui et al. NeurIPS 2026 (explicit "not only … removing input information"); Ma et al. CVPR 2022; Chang et al. 2023; Dai et al. CVPR 2024; Lee et al. EACL 2026; de Haan et al. 2019 and Wen et al. 2020 for history; the modality-competition literature for mechanism.
- GUI agents: GUIOdyssey Table 8 shows the below-never-had-it cell under controlled training (29.39 vs 75.79); VeriGUI Table 4 shows clean-history fine-tuning lowering recovery below the base under wrong history (35.0 → 29.7); HiconAgent Fig. 5 shows short-history competence decaying when only full history is trained; UI-S1 shows the history-source version.
- Not found by these searches: a GUI study that separates training-induced dependency from prompt-format shift and from task-inherent need. ScaleTrack shows the format confound is 8–11 SR; O'Connor and Andreas give the control design; LangForce and Grant et al. show the task-need confound decides the size of the effect.

**H2, own-condition performance vs adaptability: already established in general form; partly established for GUI agents.**

- General form: McKinzie et al. (performance vs worst-case robustness over all train/test subsets); Uzunoglu et al. (better with supporting context, worse without and under conflict); Yoran et al.; KAFT.
- GUI agents: GUIOdyssey Table 8 (alternative context); Agent-ScanKit (missing and wrong, public checkpoints); ConflictGUI and Faithful-Agent (conflicting); VeriGUI (wrong history).
- Contrary evidence a reviewer will cite: Super-NaturalInstructions Table 4, RA-DIT, Li et al. (NMT), π0.5, ECoT-Lite, Aguvis, GUI-Libra. In most of these the richer context is co-trained with dropout or mixing, or is an output-side target.
- Not found: missing + alternative + wrong + conflicting applied to the same controlled GUI checkpoints.

**H3, transfer asymmetry and its generality: the asymmetry is already established; its replication across GUI datasets under one controlled protocol was not found.**

- Stated for GUI by GUIOdyssey ("significantly better transferability" of high-level-trained models); present in ULN Table 3 (EMNLP 2022), McKinzie et al. ("Added at Test" vs "Missing at Test"), Hu et al. 2026 ("no/full consistently outperforms full/no"), Uzunoglu et al., BabyWalk.
- Opposite direction for the first leg: RAFT, the Flan Collection; and inside GUIOdyssey the goal-trained model does not improve when given a step instruction.
- Not found: the leg starting from a screenshot-only-trained GUI policy; the asymmetry measured on two GUI datasets with one protocol; AndroidControl's own cross cells (printed "-").

## (d) What is already established, and what was not found

**Parts of our contribution that are already established**

1. A train-input × test-input matrix as a study design (Super-NaturalInstructions 2022; McKinzie et al. 2023; Lyu et al. 2024; GUIOdyssey 2025 for GUI instruction level; ScaleTrack 2025 for GUI history format).
2. The transfer asymmetry between instruction granularities in mobile GUI navigation (GUIOdyssey Table 8) and in VLN (ULN Table 3).
3. A model trained with a rich input falling below a model that never had it once the input is removed (Ma et al.; McKinzie et al.; Sui et al.; Uzunoglu et al.; GUIOdyssey).
4. A model trained without an input exploiting it at test because the pretrained backbone can read it (McKinzie et al.; Hu et al.; Hewitt et al.; Yoran et al.).
5. The qualitative claim that test-time input matters more than training condition (Hu et al.; RA-DIT's numbers).
6. Instruction removal and wrong-instruction substitution on fine-tuned GUI agents, with a per-action view for four action types (Agent-ScanKit); conflict benchmarks with a false-execution metric (ConflictGUI); wrong-history tests (VeriGUI).
7. Per-action differences between goal-level and step-level input on AndroidControl (its Appendix E).
8. That the way absence is encoded matters at test time (Ramazanova et al.; Kim et al.; Zhao et al.; Kobayashi et al.), and that a default behaviour appears when the instruction is removed from a fine-tuned policy (Jang et al.; Grant et al.).
9. Mixed-condition or dropout training as the remedy (AndroidControl and GUIOdyssey HL+LL; ModDrop; RetRobust; Flan; Jang et al.).
10. A formal robustness criterion and metrics (Chang et al.; McKinzie et al. P and R; Sui et al. Δ_miss, Δ_uni; Fernandes et al. CXMI).

**Parts not found by these searches**

1. A screenshot-only *trained* GUI policy evaluated off-diagonal, i.e. the first row and first column of our matrix.
2. Seeds and confidence intervals on a GUI train × test matrix.
3. A variance decomposition of such a matrix (86% inference input, 5% training condition).
4. A default-action collapse analysis for a GUI agent ("wait" about 90% of the time after removal).
5. Deleting a field vs a literal placeholder *after fine-tuning with that field*, with a semantic reading of the placeholder ("none" read as first step).
6. Per-action recovery under substitution of one context for another (85% typing, 4% scroll).
7. History crossed with instruction level inside one matrix.
8. Missing, alternative, wrong and conflicting context on the same controlled checkpoints.
9. The same protocol replicated on two GUI datasets.
10. A decomposition of the off-diagonal loss into information loss, format shift and training-induced dependency for an agent.

Items 1–10 are narrow. None of them is the central question.

## (e) Recommended contribution

The central novelty is substantially covered, so the paper should not be framed as discovering that richer training context creates dependency. Recommended framing, in order of preference:

1. **A decomposition paper.** "How much of a GUI agent's failure under a changed input is lost information, how much is format shift, and how much is dependency learned in fine-tuning?" Use the eval-only vs train+eval ablation design of O'Connor and Andreas, a format-only control in the spirit of ScaleTrack and Lyu et al., and a task-need stratification in the spirit of LangForce. No GUI paper found does this, and the general-form papers (Uzunoglu, McKinzie, Sui) do not separate format shift either; Chang et al. only remark on it.
2. **A boundary-condition paper.** Our own matrix already contains a contrast the literature does not explain: the goal+history-trained model shows almost no dependency (30.6 vs 31.7 without its context) while the step-instruction-trained model shows a large one (16.7). The published results disagree on sign (item 7 of the bottom line). The claim would be that dependency scales with how nearly the context alone determines the answer, tested by a dose-response over context sufficiency and over the share of training examples that carry the context. Uzunoglu et al. have the dose-response for documents in QA; nobody was found with it for task-specification context in an agent, where the fallback is perception and not memory.
3. **A behavioural-signature and measurement paper.** Default-action collapse, placeholder semantics, and per-action recoverability, reported with McKinzie-style P and R so that numbers are comparable with prior matrices, plus the cheapest fix (mixed-condition training) and its cost.

Whichever is chosen: cite GUIOdyssey Table 8 as the origin of the asymmetry in GUI, Uzunoglu et al. as the general statement, McKinzie et al. for the matrix and metrics, and Agent-ScanKit for inference-time probing. State the screenshot-only-trained row as the new control, not as a finding.

## (f) Controls a reviewer will demand

1. **Format-shift control.** A condition that changes the prompt format but keeps the information (reordered or renamed fields, paraphrased template), and a train+eval ablation next to each eval-only ablation. Sources: ScaleTrack Table 5; Lyu et al.; O'Connor and Andreas; Chang et al.
2. **Untuned-base row.** Zero-shot Qwen2.5-VL-3B under all four inputs, so "below the never-had-it model" can also be read against "below the base" (Uzunoglu's No-SFT column; VeriGUI Table 4).
3. **Mixed-condition and context-dropout training** as a fourth training condition, with its cost on the diagonal (AndroidControl and GUIOdyssey HL+LL; Dai et al.; Yoran et al.; Jang et al.).
4. **The standard AndroidControl-Low input** (goal + step instruction + history) as a training condition. Our C has the step instruction alone; most published "Low" numbers include the goal (AndroidControl; OS-Atlas). Without it a reviewer will say C is an unusual condition.
5. **Encodings of absence:** delete field, empty string, "none", unrelated text, and a placeholder seen in training; matched vs mismatched to training (Ramazanova et al.; Kim et al.; Jang et al. found no difference in robotics).
6. **Wrong vs conflicting vs irrelevant instruction,** reported as follow-text / follow-screen / default-action rates and a false-execution rate, on all samples and on the originally-correct subset (Agent-ScanKit Table 2; ConflictGUI FEX; Yoran et al. random context).
7. **Task-inherent need.** Stratify steps by whether the screen alone determines the action (LangForce LIBERO-Goal vs Object; OmniGUI human labels); give per-action majority-class baselines and the training-label frequency of "wait".
8. **Text-only condition** (screen removed), the other half of Agent-ScanKit's structure probe. The image-swap control partly covers this.
9. **More than one backbone or scale, and LoRA vs full fine-tuning.** Uzunoglu et al. use five sizes; Lee et al. replicate under LoRA; Zhang and Bisk attribute instruction blindness to the fine-tuning recipe.
10. **Training time.** Goyal et al. show reliance rising then falling during tuning, so evaluate several checkpoints.
11. **Dose-response** in the share of training examples that carry the context (Uzunoglu k; Lee et al. 0–100%; RAFT).
12. **Statistics.** 690 steps is small: paired bootstrap over steps and seeds, episode-level clustering, and a second dataset (GUIOdyssey) with an out-of-domain split.
13. **Comparable metrics.** Report McKinzie P and R, Sui Δ_miss and Δ_uni, and say how any new adaptability score differs from CXMI and from Chang et al.'s criterion.
14. **A closed-loop or semi-online check** (UI-S1's SOP), since offline step accuracy with ground-truth history is known to diverge from online behaviour.
15. **GUIOdyssey's reversed sign.** There the goal-trained model does not gain from a step instruction (71.26 < 75.79); ours does. The replication must report this cell and explain a difference if one appears.

## (g) Could not verify, and search record

**Could not verify**

- Semantic Scholar API: every query returned HTTP 429. No Semantic Scholar search was completed.
- OpenReview: not searched directly; ICLR 2027 submissions were not visible through web search. Agent-ScanKit's acceptance status remains unknown.
- No PDF text extractor on this machine, so sources without HTML were not read: the ICCV version of the GUIOdyssey supplement (arXiv v2 HTML was read instead), "STAGE: Diagnosing Semantic Transfer at Grounded Execution in Embodied Agents" (Findings of EMNLP 2026, aclanthology 2026.findings-emnlp.1148) [S], MissMAC-Bench and Flex-M3 (ACL Anthology) [S]. STAGE is an NLP-venue wrong-instruction paper for embodied agents and should be read before submission.
- Figure-only results: HiconAgent Figs. 2, 3, 5, 7; Agent-ScanKit Figs. 6, 8; Lee et al. Figs. 2, 3, 6; Hu et al. Fig. 1 beyond the three values in the text; π0.5 Fig. 13; LIBERO-Plus Fig. 3.
- Super-NaturalInstructions Table 4 is an image; cells come from the delegated reader's reading of the figure PDF in the arXiv source.
- Agent-ScanKit Table 3: whether values are accuracy retained or another reliance score, and whether the episode goal stays in the prompt when the atomic instruction is removed.
- Venues not stated on arXiv: HiconAgent (CVPR 2026 inferred from a CVF URL), McKinzie et al. (ICML 2023 from a secondary citation), Yoran et al., AitZ, History-Aware Reasoning.
- [R2] entries: numbers in sections 19, 21, 24, 26 (tables) and 28 were read by a delegated reader. I confirmed 29 quoted strings by exact match and re-read the tables of the papers marked [R], not the rest.
- Xie and Alanwar (arXiv 2609.07474) and ICBench (arXiv 2603.06001): known only from Jang et al.'s related-work text [M].
- Internal inconsistencies noticed in sources: OmniGUI prose (10.5) vs its Table 4 (−9.0); Agent-ScanKit says 18 agents in the setup and 19 in the appendix; Ma et al. Tables 1, 6, 7 share cells (flagged by the delegated reader).
- Seen in search results, not opened: "Learn from Move" (arXiv 2610.16720), PAL-UI (2510.00413), "Turbocharging Web Automation" (2507.21369), MemGUI-Agent (2606.19926), SMAN-Bench, "Lost in Recovery" (2610.27954).

**Search queries issued by me** (arXiv API unless marked; web = web search)

- `ti:Weasel`; `ti:AmbiBench OR (ti:ambiguous AND ti:GUI) OR (ti:ambiguity AND abs:"GUI agent")`; `(ti:memory OR ti:history) AND ti:benchmark AND (abs:"GUI agent" ...)`; `ti:"MemU" OR ti:"MemUBench" OR ti:"MemU-Bench"`; `ti:"UI-S1"`
- GUI-agent abstract filter AND (`"history dropout" OR "instruction dropout" OR "context dropout" OR "modality dropout" OR "goal dropout"`): no hits
- GUI-agent filter AND (`"without the instruction" OR "instruction-free" OR "instruction-agnostic" OR "without instructions" OR "missing instruction" OR "instruction removal"`)
- GUI-agent filter AND (`"over-reliance" OR overreliance OR shortcut OR shortcuts`) AND (`history OR instruction`)
- GUI-agent filter AND (`"low-level instruction(s)" OR "step-level instruction" OR "step instructions"`) AND (`transfer OR mismatch OR dependence OR reliance OR robust`)
- GUI-agent filter AND `history` AND (`"train-test" OR "training-inference" OR mismatch OR missing OR corrupted OR perturb`)
- GUI-agent filter AND (`"wrong instruction" OR "conflicting instruction" OR "instruction conflict" OR "misleading instruction" OR "counterfactual instruction" OR "instruction perturbation" OR infeasible`)
- GUI-agent filter AND (`"exposure bias" OR "ground-truth history" OR "expert history" OR "self-generated history" OR "offline-online gap" OR "history mismatch"`)
- GUI-agent filter AND (`memoriz OR spurious OR prior`) AND `instruction` AND (`probing OR perturbation OR counterfactual`): no hits
- `abs:"context addiction" OR abs:"train-time context" OR abs:"training-induced dependence/dependency/reliance"`
- agents AND fine-tuning AND (`"context reliance" OR "context dependence" OR "context dependency" OR "reliance on context"`)
- vision-language AND fine-tuning AND `"trained with" AND "tested without"`: no hits
- web: `GUI agent trained on low-level instructions evaluated on high-level instructions transfer asymmetry AndroidControl GUIOdyssey "trained on" "tested on" instruction granularity mismatch 2026`
- web: `mobile GUI agent fine-tuning "history dropout" OR "random history masking" OR "instruction dropout" OR "context dropout" robustness missing history at inference`
- web: `GUI agents ignore the instruction: screenshot-only baseline, goal-blind action prediction, "without the task" Mind2Web OR AndroidControl OR AITW shortcut analysis`
- web: `web agent Mind2Web OR WebLINX fine-tuned input ablation "without the instruction" OR "no instruction" OR "without history" trained with history evaluated without history train-test mismatch`
- web: `GUI agent "context dependency" OR "context dependence" OR "context reliance" training richer context fine-tuning adaptability "cross-condition" evaluation screenshot goal history step instruction 2026 arXiv`
- web: `openreview GUI agent fine-tuned with low-level instructions "collapses" OR "fails" when instruction missing predicts "wait" default action learned helplessness input ablation AndroidControl`
- web (aclanthology.org, openreview.net only): `GUI agent input ablation train test condition matrix instruction history screenshot "trained with" "tested with" asymmetric transfer fine-tuned VLM mobile agent`
- web: `ICLR 2027 submission GUI agent "over-reliance" low-level instruction OR history shortcut fine-tuning "missing" OR "removed" context robustness analysis`
- web: `vision-language agent fine-tuning "privileged" context OR "oracle hints" OR "subgoal" in the prompt during training harms performance when unavailable at test time dependency LLM agent 2026`
- Semantic Scholar (all failed with 429): three GUI queries on instruction ablation, context dependence and granularity mismatch.

**Delegated searches.** Three delegated readers covered robotics/VLN (18 web queries), multimodal learning (14 web queries, 6 arXiv API queries) and NLP (17 web queries). Their query themes: instruction blindness and empty / wrong instructions in VLAs; classifier-free-guidance and language / proprioception / history dropout; train × test instruction granularity in VLN and ALFRED; reasoning dropout and subtask conditioning; multimodal-trained vs unimodal-trained under a missing modality; asymmetric robustness; zero-filling vs token dropping vs learned placeholder; modality-reliance metrics; privileged-information training; retrieval-tuned vs closed-book-tuned with and without documents; prompt-template mismatch after fine-tuning; placeholder vs omitted field; hint or rationale in the input during training; context dropout in document-level MT; hypothesis-only training crossed with full-input testing (not found).

Absence in this audit means these searches did not surface such work. The earlier check missed Agent-ScanKit until a "memorization" phrasing was tried, and this audit found the two most threatening general-form papers only through the phrases "context addiction" and "train-test modality mismatch". Re-search before submission with: context addiction, information abundance, missing at test, added at test, train-time context, instruction blindness, over-compliance, faithfulness.

## (h) Corrections to `../cross_condition/novelty_check.md`

1. **Wrong: "none of these holds the backbone and data fixed while varying only the training input" (its H2 verdict).** GUIOdyssey Table 8, which the same file tabulates, does exactly that for instruction level; ScaleTrack does it for history format.
2. **Wrong: "No prior work separates [missing information from format shift]" (its Sec. 5, item 3).** O'Connor and Andreas (ACL 2021) design for exactly this; Chang et al. discuss it; Lyu et al. isolate format alone. Not found *for GUI agents* is the supportable statement.
3. **Wrong detail: "X-VLA 94% → 10% under wrong prompts".** In Grant et al. (arXiv 2603.19233) the 10% is under a *null* prompt; wrong-object prompts give 4–10%.
4. **Largest omission.** Neighbouring fields were listed as "[M] method lineage". Uzunoglu et al. 2026, McKinzie et al. 2023, Sui et al. 2026, Lee et al. 2026, Super-NaturalInstructions Table 4, Hu et al. 2026 and ULN 2022 all bear directly on the hypotheses and were absent.
5. **Imprecise: HiconAgent "removal of history tokens".** Only history *screenshot* tokens are dropped, after layer k; action tokens are kept. Its Fig. 5 result (short-history quality decays when only full history receives gradients) was missed.
6. **Missed relevance: "Don't Act Blindly … No input ablation".** It has a wrong-history benchmark and a training-composition ablation in which clean-history fine-tuning lowers recovery below the base model.
7. **Venue: HiconAgent "CVPR 2026".** The arXiv record does not state it; it rests on a CVF URL.
8. **Count: "nine fine-tuned GUI agents" for Agent-ScanKit.** The paper says 18 (19 in its appendix); nine appear in Tables 2–3.
9. **GUI-PRISM's "MLP baseline 11.6 / 26.6"** is an action-head ablation with a frozen backbone and has no bearing on an instruction-free baseline.
10. **Confirmed correct on re-reading [S] → [R]:** GUIOdyssey Table 4, ScaleTrack Table 5, HiconAgent Tables 5–6, Faithful-Agent Tables 4 and 14, OmniGUI Table 4, VeriGUI per-action table, AitZ Table 6, AndroidControl Tables 8–11, Agent-ScanKit Tables 2–3.

# Novelty check: train-condition × test-condition input matrix for GUI agents

Searched 2026-11-26. Extends `../literature_review.md` (searched through 2026-11-25); papers already tabulated there are only re-listed here when they bear directly on H1–H5.

## 0. Bottom line

- **The earlier review's point 4 ("nobody was found measuring whether GUI navigation agents need the instruction") is no longer safe to state.** Agent-ScanKit (arXiv 2510.00496, Oct 2025) removes the instruction (screen-only) and removes the screen (instruction-only) at inference for nine fine-tuned GUI agents, on AndroidControl among others, and reports the result per action type. The earlier review missed it.
- **A train-instruction × test-instruction matrix already exists for mobile GUI navigation.** GUIOdyssey (ICCV 2025), supplementary Table 8, trains on high-level, low-level or both and tests on each. AndroidControl's own appendix has the same table with the two cross cells left empty.
- **Per-action-type differences between goal-level and step-level input are already in the AndroidControl paper** (appendix confusion matrices and argument-accuracy table).
- What was **not** found: a screenshot-only *trained* GUI policy; a matrix that includes it; goal-only vs goal+history vs step-instruction on one model; a full six-action profile over all input conditions; a probe-derived label validated against a fine-tuned VLM's input-removal sensitivity.

| Hypothesis | Verdict | One-line reason |
|---|---|---|
| H1 | Partly shown (and near-definitional) | Not found in this exact form for GUI, but separate-training comparisons exist (AndroidControl Table 11, GUIOdyssey Table 8, Aguvis Table 17) and the claim is true by construction for a model that never saw an instruction |
| H2 | Already shown in aggregate | GUIOdyssey Table 8 (86.88 → 29.39 AMS when a step-instruction-trained model is given goals); Agent-ScanKit (instruction or screen removed at inference); ScaleTrack (history-format mismatch); HiconAgent (history tokens dropped) |
| H3 | Partly shown | Same-checkpoint goal+history vs step-instruction gap, by action type, is in AndroidControl Tables 8–10; history is never isolated and no model trained without step instructions is tested |
| H4 | Partly shown | AndroidControl Tables 8–10, Agent-ScanKit Table 3, AitZ Table 6 each give a per-action-type view of one input contrast; no full profile over screen / goal / history / step instruction |
| H5 | Not found | Nearest: human dependency labels predicting modality-removal sensitivity in zero-shot models (OmniGUI); weak-model signals transferring to a main model in NLP |

## 1. How to read the entries

Verification level per paper:

- **[R]** I downloaded the paper's HTML or PDF, extracted the text and read the cited table or passage myself. Numbers are copied from that text.
- **[S]** The paper's page was opened through a page-summarising fetch tool. Numbers are as relayed by that tool and **must be re-read against the PDF before citing**.
- **[M]** Only the arXiv metadata and abstract record was opened (title, authors, comment field). Descriptions are from the abstract.

Venue is given only where the arXiv comment field or a proceedings URL stated it; otherwise "preprint".

## 2. Closest prior work (GUI agents)

### 2.1 Agent-ScanKit — the most threatening paper [R]

- **Title.** Agent-ScanKit: Unraveling Memory and Reasoning of Multimodal Agents via Sensitivity Perturbations
- **Authors / venue.** Pengzhou Cheng et al. (8 authors), arXiv 2510.00496v3, Oct 2025. Preprint. The text carries an ICLR ethics statement and an OpenReview forum exists (`openreview.net/forum?id=Qg0SnLzN1o`), but that page was blocked by a browser check, so acceptance status is **unknown**.
- **URL.** https://arxiv.org/abs/2510.00496 (code: github.com/CTZhou-byte/Agent_ScanKit)
- **Overlapping experiments.**
  1. *Structure-guided probing* (Sec. 4.3, Table 3). "Visual shortcut": the agent keeps only the current screen, i.e. the instruction is removed. "Action shortcut": the agent keeps only the atomic (step-level) instruction, i.e. the screen is removed. Reported per action type for Scroll, Wait, Press, Complete. Run in the low-level setting on samples the agent originally got right.
  2. *Text-guided probing* (Sec. 4.2, Table 2). Token level: the first word of the step instruction is replaced by `[]`. Sentence level: the step instruction is replaced by a wrong one ("Click the Amazon APP"). Run on steps needing text (Type, OpenApp).
  3. *Appendix B.3.2* (Figure 8). Four-way ablation of visual modality × atomic instruction under object masking.
  4. *Appendix B.1* (Figure 6). Type and SR per action type on AndroidControl under low- and high-level settings.
- **Models and data.** OS-Atlas, OS-Genesis, UI-TARS (SFT, DPO, 1.5), Aguvis-7B, OdysseyAgent-7B, GUI-R1, GUI-Owl, AgentCPM-GUI; AndroidControl, AITZ, GUI-Odyssey, GUI-Act, OmniAct. All are public checkpoints evaluated with official prompts; nothing is trained.
- **Numbers (Table 3, "higher values indicate stronger reliance").** Visual shortcut, Scroll / Wait / Press / Complete: OS-Atlas-Pro-7B 71.3 / 67.2 / 90.5 / 64.1; Aguvis-7B 49.8 / 87.5 / 99.6 / 89.2; UI-TARS-7B-SFT 42.2 / 68.1 / 11.9 / 49.7; OS-Genesis-7B 19.0 / 46.9 / 27.1 / 10.9; GUI-Owl-7B 16.8 / 76.3 / 1.83 / 75.6. Action shortcut, same order: OS-Atlas-Pro-7B 67.1 / 82.4 / 51.4 / 46.5; Aguvis-7B 47.8 / 96.8 / 94.8 / 0.13; UI-TARS-7B-SFT 37.5 / 99.2 / 85.2 / 98.5.
- **Numbers (Table 2, drop in Type / SR).** Sentence-level substitution: OS-Genesis-7B 67.7 / 85.4; UI-TARS-7B-SFT 70.4 / 76.0; GUI-Owl-7B 70.1 / 97.7; Aguvis-7B 3.10 / 6.60; OS-Atlas-Pro-7B 9.50 / 20.1. Token-level: Aguvis-7B 0.30 / 5.20; OS-Genesis-7B 30.5 / 57.1.
- **Numbers (App. B.3.2).** UI-TARS-7B-SFT with neither visual modality nor atomic instruction: 39.7% Type, 15.1% SR. Adding the visual modality: 81.3% Type, 53.8% SR. Authors: "atomic instructions provide only a marginal benefit".
- **Stated findings.** "current models exhibit pronounced action shortcuts in Wait and Press actions, which require minimal visual involvement"; Scroll "suggest[s] ... joint visual–semantic decision-making"; low values under instruction substitution "reflect dependence on visual memory".
- **Bears on.** H2 (strongly), H4 (strongly), H3 (weakly, via B.1).
- **What it does not do.** No controlled training; training inputs differ across the checkpoints, so a drop cannot be attributed to the trained-with input. No screenshot-only *trained* model. Structure-guided probing omits click, type and open_app, and is restricted to originally-correct samples. No history manipulation. No goal-vs-step substitution inside one checkpoint beyond the high/low figure.
- **Unsure.** Whether Table 3 values are accuracy retained or another reliance score (the text defines a shortcut by small ΔP, the caption says higher = more reliance). Whether the episode goal stays in the prompt when the atomic instruction is removed.

### 2.2 GUIOdyssey — an existing train × test instruction matrix [R]

- **Title.** GUIOdyssey: A Comprehensive Dataset for Cross-App GUI Navigation on Mobile Devices
- **Authors / venue.** Quanfeng Lu et al., ICCV 2025 (arXiv comment; CVF open-access page exists). arXiv 2406.08451v2.
- **URL.** https://arxiv.org/abs/2406.08451
- **Overlapping experiment.** Supplementary Sec. 10.3, Table 8, "Transferability of instructions at different levels of granularity". OdysseyAgent trained on HL, LL, or HL+LL instructions (Train-Random) and tested on HL and LL (Test-Random), metric AMS.

| Test \ Train | HL | LL | HL + LL |
|---|---|---|---|
| HL | 75.79 | 29.39 | 78.96 |
| LL | 71.26 | 86.88 | 88.84 |

- **Reading.** A step-instruction-trained model given only goals falls from 86.88 to 29.39. A goal-trained model given step instructions scores 71.26, below its own goal-level score (75.79) and far below the step-trained model (86.88). Authors: "models trained on high-level instructions exhibit significantly better transferability across different levels of instruction granularity".
- **Also.** Table 4 ablates history (none / action / screenshot / context) under HL only: overall AMS 55.60 (none) → 63.44 (action) → 66.84 (all three) [S].
- **Bears on.** H2 (directly: this is the B-vs-C block of our matrix), H1, H3.
- **What it does not do.** No screenshot-only condition. No per-action breakdown. History is held fixed across the matrix. One aggregate metric, one split, no seeds. A summarising tool first returned this table transposed; the layout above is from the HTML and matches the prose.
- **Unsure.** Whether the LL test prompt also contains the HL goal.

### 2.3 AndroidControl — per-action goal-vs-step differences, and an incomplete matrix [R]

- **Title.** On the Effects of Data Scale on UI Control Agents
- **Authors / venue.** Wei Li et al., NeurIPS 2024 Datasets and Benchmarks (arXiv comment). arXiv 2406.03679v6.
- **URL.** https://arxiv.org/abs/2406.03679
- **Setup that matters.** The HL prompt holds the goal plus action history; the LL prompt holds the goal, the step instruction and action history. So HL-vs-LL on one checkpoint is "goal + history" versus "goal + history + step instruction". The screen is a text (accessibility) representation and the model is PaLM 2S with LoRA, not a VLM on pixels.
- **Overlapping experiment 1 (App. E.2, Table 11).** Step accuracy: trained on HL → tested HL 63.6; trained on LL → tested LL 83.4; trained on HL+LL → 63.6 HL, 85.4 LL. **The two cross cells (HL-trained tested on LL, LL-trained tested on HL) are printed as "-".**
- **Overlapping experiment 2 (App. E.1, Tables 8–9).** Action-type accuracy (confusion-matrix diagonal) of one LoRA-tuned model, HL vs LL input:

| Action | HL | LL | Gap |
|---|---|---|---|
| click | 88.1 | 93.3 | 5.2 |
| input_text | 76.0 | 84.8 | 8.8 |
| long_press | 71.4 | 75.0 | 3.6 |
| navigate_back | 64.9 | 93.7 | 28.8 |
| open_app | 93.3 | 98.5 | 5.2 |
| scroll | 70.9 | 90.4 | 19.5 |
| wait | 68.6 | 76.0 | 7.4 |
| terminate | 38.6 | 67.5 | 28.9 |

- **Overlapping experiment 3 (Table 10).** Argument accuracy given a correct type, HL / LL: click 76.2 / 85.6; input_text 75.9 / 85.7; long_press 60.0 / 66.7; open_app 85.6 / 88.0; scroll 90.6 / 91.0.
- **Stated finding.** "The most challenging actions are terminate, navigate_back, and wait. These actions are generally not explicit in a user instruction ... therefore requiring further reasoning and pre-knowledge of the task flow."
- **Main table.** LT-all-r64: 71.5 (HL) vs 86.6 (LL).
- **Bears on.** H3 (the "varies by action type" clause is visible here), H4, H1.
- **What it does not do.** No instruction-free baseline, no history ablation, no cross cells, no per-action step accuracy, model trained on both levels only.

### 2.4 Other GUI papers with a relevant experiment

| Paper | Venue / ID | Overlapping experiment and numbers | Bears on | Level |
|---|---|---|---|---|
| ScaleTrack: Scaling and back-tracking Automated GUI Agents (Jing Huang et al.) | preprint, arXiv 2505.00416, https://arxiv.org/abs/2505.00416 | Table 5, AndroidControl-High, "Train-Test" format of previous actions (step-instruction text vs raw action). Type / Grounding / SR: Action-Action 89.2 / 75.2 / 77.4; Instruction-Instruction 88.3 / 73.7 / 76.1; Instruction-Action 81.8 / 71.6 / 66.7; Action-Instruction 82.3 / 66.2 / 68.3. "keeping the same settings for training and testing will get better performance, otherwise accuracy will decrease". A pure format mismatch costs 8–11 SR with no information removed | H2 (confound to control) | S |
| HiconAgent: History Context-aware Policy Optimization for GUI Agents (Xurui Zhou et al.) | CVPR 2026 (CVF URL), arXiv 2512.01763, https://arxiv.org/abs/2512.01763 | Inference-time removal of history tokens from a trained Qwen2.5-VL-3B at layer k. Table 5, AndroidControl SR: no drop 52.29; drop from layer 1 / 3 / 6 / 12: 46.11 / 46.92 / 47.34 / 47.89. Table 6: action-only history 43.33 vs actions+screens 52.29. Figure 2: preferred history length "varies across samples and action types" (figure only, no numbers in text). Figure 7: per-action gains | H2, H4 | S |
| Android in the Zoo: Chain-of-Action-Thought for GUI Agents (Jiwen Zhang et al.) | Findings of EMNLP 2024, arXiv 2403.02713, https://arxiv.org/abs/2403.02713 | Table 6: Auto-UI fine-tuned with extra inputs (screen description, previous action result) and extra outputs (action think, next-action description), reported per action type. Baseline vs +previous action result: SCROLL 74.88 → 78.54; CLICK match 12.72 → 29.39; TYPE match 67.80 → 79.40; PRESS 49.09 → 55.35; STOP 60.12 → 79.17. Adding outputs only drops SCROLL to 27.62. Each row is a separately trained model | H4 | R |
| Aguvis: Unified Pure Vision Agents for Autonomous GUI Interaction (Yiheng Xu et al.) | ICML 2025 (arXiv comment), arXiv 2412.04454, https://arxiv.org/abs/2412.04454 | Table 17: training without inner monologue (which carries the step-level instruction). AndroidControl High 61.5 → 60.3; Low 80.5 → 69.1; ScreenSpot 84.4 → 79.3. "incorporating low-level instructions from the training data improves the accuracy of the model's action execution" | H1 | R |
| Faithful Mobile GUI Agents with Guided Advantage Estimator (Haowen Hu et al.) | preprint, arXiv 2605.01208, https://arxiv.org/abs/2605.01208 | "Trap" split built by instruction and UI perturbations on AndroidControl and AITZ. Table 14, SR: Qwen3-VL-8B 28.30 (Instruction-Trap) / 5.10 (UI-Trap); after their training 69.06 / 83.50. Table 4: training on general data only gives Trap SR 16.84 | H2 | S |
| OmniGUI: Benchmarking GUI Agents in Omni-Modal Smartphone Environments (Felix Henry et al.) | preprint, arXiv 2605.18758, https://arxiv.org/abs/2605.18758 | Human per-episode dependency labels (AV-Critical / Supportive / Present; κ = 0.84), then modality removal at inference by label. Gemini 3 Pro EM, full → image only: AV-Critical 57.9 → 48.9; AV-Present 69.0 → 68.9. Zero-shot models; the instruction is never removed | H5 (closest analogue), H4 | S |
| Focused Omni-Modal GUI Agents (Fuyao Zhang et al.) | preprint, arXiv 2610.26203, https://arxiv.org/abs/2610.26203 | Per-step modality "usefulness / dominance" from the change in ground-truth action log-likelihood when one stream (screenshot, audio, video, action history) is ablated. Dominant modality switches on 45.3% of adjacent steps. Labels are descriptive; not used for selection and not validated against the trained model | H4, H5 | S |
| Android in the Wild (Christopher Rawles et al.) | NeurIPS 2023 D&B, arXiv 2307.10088 | BC-single 68.7 vs BC-history 73.1 (standard split). No instruction-free baseline, no per-action analysis | H3 (background) | S |
| CoCo-Agent (Xinbei Ma et al.) | Findings of ACL 2024, arXiv 2402.11941 | Table 5 ablates caption, layout, history; goal and screenshot are present in every row. History 0 → 8 full actions: 64.29 → 69.92 | background | S |
| Less is More (SimpAgent) (Gongwei Chen et al.) | ICCV 2025, arXiv 2507.03730 | Pilot on AITW, Qwen2-VL-2B: current observation only 62.5; +4 actions +3.5; +4 observations +3.0 | H3 (background) | R |
| GUI-R1 (Run Luo et al.) and UI-R1 (Zhengxi Lu et al.) | preprints, arXiv 2504.10458, 2503.21620 | UI-R1 is trained on 136 low-level steps with no history and is later evaluated on AndroidControl-High by GUI-R1 (SR 45.44 vs 66.44 on Low). GUI-R1: "RL training focused on low-level tasks is insufficient for handling complex high-level instructions". Not a clean comparison: zero-shot Qwen2.5-VL-3B scores about the same | H2 (weak) | S |
| Don't Act Blindly (Yuzhe Zhang et al.) | ACL 2026 main (arXiv comment), arXiv 2604.05477 | Per-action step accuracy on AndroidControl-High for nine models (e.g. UI-TARS-7B: click 45.3, scroll 81.4, input_text 35.8, navigate_back 51.2, open_app 2.8, wait 48.6). No input ablation | H4 (background) | S |
| Falcon-UI (Huawen Shen et al.) | preprint, arXiv 2412.09362 | Instruction-free pre-training on an auto-generated navigation corpus, then instruction tuning. Uses instruction-free data as a stage, not as a control | H1 (background) | M |
| Towards Omni-dimensional GUI Agent Navigation with Masked Trajectory Prediction (Yan Zhang et al.) | EMNLP 2026 (arXiv comment), arXiv 2609.25769 | Masks reasoning, actions and screenshots in trajectories for training. The instruction stays unmasked; no instruction-free or missing-input evaluation | none (checked, ruled out) | S |

### 2.5 Named systems checked for an instruction-blind baseline

Keyword scan of the arXiv HTML text (patterns: without / no / masked instruction or goal, instruction-free, screen-only, blind, shortcut, `w/o` variants) returned **no instruction-removal experiment** in: OS-Atlas (2410.23218), Aguvis (2412.04454), UI-TARS (2501.12326), ShowUI (2411.17465), SeeClick / ScreenSpot (2401.10935), AndroidWorld (2405.14573), GUI-Libra (2602.22190), AutoGLM (2411.00820), SimpAgent (2507.03730), AMEX (2407.17490), AndroidControl-Curated (2510.18488), AndroidLens (2512.21302). AITW and CoCo-Agent: none, per summarising fetch. This is a keyword scan, not a full reading. CogAgent and Mind2Web were **not** scanned; web searches for a no-task baseline on Mind2Web returned nothing.

## 3. Neighbouring areas (key references only)

All [M] unless noted. These establish that the *method* (partial-input baselines, input removal at test time) is standard, which limits how novel the framing can be.

| Paper | Venue | What it shows | Bears on |
|---|---|---|---|
| Shifting the Baseline: Single Modality Performance on Visual Navigation & QA (Thomason, Gordon, Bisk), arXiv 1811.00613 | NAACL 2019 | Unimodal ablations on three navigation/QA datasets; up to 29% absolute over published baselines | H1, H2 |
| ALFRED (Shridhar et al.), arXiv 1912.01734 | CVPR 2020 | Table 3 has No Language, No Vision, Goal-only and Instructions-only rows. "Instructions-only performs similarly to using both"; Goal-only "is insufficient". Sub-goal success: No Language 59 (seen) vs Seq2Seq 67 [S] | H3 (direct analogue of goal vs step instructions) |
| Annotation Artifacts in NLI Data (Gururangan et al.), arXiv 1803.02324 | NAACL 2018 | Hypothesis-only classifier: about 67% on SNLI, 53% on MultiNLI | method lineage |
| Hypothesis Only Baselines in NLI (Poliak et al.), arXiv 1805.01042 | *SEM 2018 | Partial-input baseline beats majority on many of ten datasets | method lineage |
| How Much Reading Does Reading Comprehension Require? (Kaushik, Lipton), arXiv 1808.04926 | EMNLP 2018 | Question-only and passage-only models often perform well | method lineage |
| Making the V in VQA Matter (Goyal et al.), arXiv 1612.00837; Don't Just Assume; Look and Answer (Agrawal et al.), arXiv 1712.00377 | CVPR 2017 / 2018 | Language priors in VQA | method lineage |
| LangForce (Lian et al.), arXiv 2601.15197 | ICML 2026 (arXiv comment) | Trains a vision-only prior next to the language-conditioned policy; per-sample PMI as a loss. The robotics counterpart of our condition A | H1, H5 |
| LIBERO-Plus (Fei et al.), arXiv 2510.13626; LIBERO-PRO (Zhou et al.), arXiv 2510.03827 | preprints | VLAs "largely insensitive to language variations"; outputs "remain unchanged even when given corrupted instructions" | H2 |
| Are Multimodal Transformers Robust to Missing Modality? (Ma et al.), arXiv 2204.05454 | CVPR 2022 | Transformers trained with all modalities are sensitive to a missing one at test time | H2 |
| Learning from others' mistakes (Sanh et al.), arXiv 2012.01300; Towards Debiasing NLU Models from Unknown Biases (Utama et al.), arXiv 2009.12303; Don't Take the Easy Way Out (Clark et al.), arXiv 1909.03683 | ICLR 2021 (per search listing) / EMNLP 2020 / EMNLP 2019 | Errors of a weak or partial-input model identify the examples on which the main model would rely on bias | H5 |
| Selection via Proxy (Coleman et al.), arXiv 1906.11829 | ICLR 2020 | A small proxy model gives useful per-example selection signals for a larger target | H5 |
| Deep Learning Through the Lens of Example Difficulty (Baldock et al.), arXiv 2106.09647; Dataset Cartography (Swayamdipta et al.), arXiv 2009.10795 | preprint / EMNLP 2020 | Probe-based and training-dynamics-based per-example categories | H5 |
| Fine-Tuning can Distort Pretrained Features (Kumar et al.), arXiv 2202.10054 | ICLR 2022 | Frozen-feature probes and fine-tuned models diverge out of distribution; a reason H5 may fail | H5 (caution) |

Already in the earlier review and still relevant: Are You Looking? (VLN), Diagnosing VLN, LangGap, LIBERO-CF, GUI-Primitives (blank-canvas control), DemInf.

## 4. Verdict per hypothesis

**H1 — partly shown, and close to definitional.** No GUI paper was found that trains a screenshot-only policy and compares its instruction-conditioning with a step-instruction-trained one. But separate-training comparisons across instruction levels exist (AndroidControl Table 11, GUIOdyssey Table 8, Aguvis Table 17), LangForce does the equivalent in robotics, and a model that never received an instruction cannot be instruction-conditioned. Reviewers will read H1 as a sanity check, not a finding.

**H2 — already shown in aggregate.** GUIOdyssey Table 8 shows the drop when the trained-with instruction level is replaced (86.88 → 29.39). Agent-ScanKit shows drops when the instruction or the screen is removed from public fine-tuned agents. ScaleTrack and HiconAgent show it for history format and history tokens. What remains open is attribution: none of these holds the backbone and data fixed while varying only the training input, and ScaleTrack shows that format mismatch alone costs 8–11 SR.

**H3 — partly shown.** AndroidControl reports, for one checkpoint, goal+history versus goal+history+step-instruction, with action-type gaps from about 5 points (click, open_app) to about 29 (navigate_back, terminate). ALFRED is the embodied analogue. Not shown: the contribution of history separated from the goal, the same contrast on a model trained without step instructions, and per-action step accuracy on pixels.

**H4 — partly shown.** Three papers give a per-action view of one input contrast each: AndroidControl (goal vs step), Agent-ScanKit (screen-only vs instruction-only, four action types), AitZ (added inputs). Agent-ScanKit states the qualitative conclusion outright for Wait, Press and Scroll. A complete profile for click, type, scroll, open_app, back and wait across all four input sources was not found.

**H5 — not found.** No work was found that derives input-dependency categories from a frozen-feature probe and tests them against a fine-tuned VLM's input-removal sensitivity. OmniGUI does the analogous test with human labels and zero-shot models; Focused Omni-Modal derives ablation-based labels but does not validate them. NLP weak-learner debiasing and Selection via Proxy make the general idea (cheap model predicts the expensive model's per-example behaviour) familiar.

## 5. What would be new in the matrix experiment

1. **A screenshot-only trained GUI policy as a measured prior.** Condition A, evaluated on all action types and all steps, is the GUI counterpart of LangForce's vision-only branch. Agent-ScanKit only removes the instruction from instruction-trained checkpoints, on four action types, on originally-correct samples.
2. **A controlled 3 × 3 matrix with one backbone and one dataset.** GUIOdyssey has a 3 × 2 block on instruction level only, one aggregate metric, no seeds. Adding condition A and filling AndroidControl's two empty cells is new.
3. **Separating missing information from format shift.** Within-checkpoint removal plus substitution, with a format-only control. No prior work separates the two; ScaleTrack shows the confound is large.
4. **History crossed with instruction level.** Goal-only vs goal+history vs step instruction on the same model is still open (gap 4 of the earlier review's area D stands).
5. **A six-action dependency profile on step accuracy**, including click, type and open_app, which Agent-ScanKit's structure-guided probe leaves out.
6. **The probe-to-VLM link (H5).** New if it holds; report agreement per category and per action type, and report it if it fails.

Consequences for the write-up:

- Do not claim to be first to test instruction removal in GUI agents, first to cross train and test instruction levels, or first to show per-action differences. Cite Agent-ScanKit, GUIOdyssey Table 8 and AndroidControl App. E for those.
- Drop H1 as a headline claim. State H2 as quantification and attribution under controlled training, not as discovery.
- Expected reviewer controls: wrong-instruction substitution (Agent-ScanKit's sentence-level probe), empty slot vs absent slot, a prompt-format-only shift, per-action majority-class baselines, and results on all samples as well as originally-correct ones.
- `../literature_review.md` point 4 and area C gap 1, and the first bullet under "Why it is novel" in `../recommended_paper_proposal.md`, need correcting. Those files were not modified.

## 6. Could not verify

- Agent-ScanKit: publication status; exact definition of the Table 3 values; whether the goal remains when the atomic instruction is removed; Figure 6 and Figure 8 values beyond those quoted in text.
- GUIOdyssey: composition of the LL test prompt; Table 4 numbers (summarising fetch only).
- ScaleTrack: the row semantics of Table 5 are inferred from the "Train-Test" header; the paper does not define them.
- AitZ Table 6: check-mark columns did not survive text extraction for rows 8–10. Rows 2–7 are unambiguous from mark counts and the prose.
- HiconAgent: the "varies across action types" statement is from a figure description relayed by the fetch tool.
- Sanh et al. venue (ICLR 2021): from a search listing; the proceedings page was not opened.
- Seen in search results only, not opened, so not relied on: ConflictGUI / "Do GUI Agents Know When Not to Act?" (2609.03438), "Naive Visual Memory is Not Enough" (2606.14106), MGA (2510.24168), AmbiBench RQ1, PACT (2611.22591), GUI-PRISM (2611.32097, MLP baseline 11.6 / 26.6 on AC high / low), "Smoothing Grounding and Reasoning" (2503.00401), RealGUINoise (2609.38184), a mechanistic VLA paper reporting X-VLA 94% → 10% under wrong prompts.
- CogAgent, Mind2Web, WebLINX: no instruction-blind baseline surfaced in search, but the papers were not read for it.

## 7. Queries that returned no matching work

About 35 web queries. Those aimed at the open gaps, as issued:

- `GUI agent "without instruction" OR "instruction-free" OR "goal-free" baseline screenshot only action prediction AndroidControl shortcut bias`
- `"instruction-agnostic" OR "task-blind" OR "goal-blind" GUI agent action prediction mobile UI screenshot baseline accuracy`
- `openreview ICLR 2027 submission GUI agent shortcut "instruction-blind" OR "goal-blind" OR "screenshot-only baseline" offline benchmark AndroidControl analysis`
- `GUI agent offline benchmarks "most frequent action" OR "frequency prior" OR "prior-only" OR "history-only" baseline step accuracy inflated AndroidControl AITW critique 2026`
- `GUI agent training "instruction dropout" OR "goal dropout" OR "history dropout" OR "modality dropout" robustness mobile agent fine-tuning`
- `fine-tuned GUI agent "trained with" history "evaluated without" OR "inference-time ablation" goal history low-level instruction "same checkpoint" AndroidControl`
- `GUI agent history ablation "AndroidControl-Low" "without history" "with history" low-level instruction makes history unnecessary`
- `GUI agent "screen-sufficient" OR "instruction-dependent" OR "goal-dependent" steps analysis trajectories which steps require the goal`
- `GUI agent input ablation per action type table "CLICK" "SCROLL" "TYPE" "PRESS" history instruction "low-level instruction" contribution analysis`
- `probing frozen features predict fine-tuned model behavior per-example sensitivity input ablation "partial-input" probe predicts shortcut reliance fine-tuned vision-language model`
- `linear probe frozen vision-language features predicts fine-tuned model per-example correctness "proxy" data selection VLM agreement between probe and fine-tuned LoRA model`
- `probing GUI agent hidden states linear probe OR attention analysis instruction tokens vs screenshot tokens vs history tokens`

Absence means these queries did not surface such work. Agent-ScanKit was missed by four similar queries in the earlier review and found here only through a "memorization" phrasing, so another miss is plausible. Re-search before submission with: memorization, memory vs reasoning, sensitivity perturbation, faithfulness, spurious reasoning, over-compliance.

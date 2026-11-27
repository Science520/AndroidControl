# Literature review (searched through 2026-11-25)

**How this was produced.** Four parallel web searches, one per area, each restricted to papers whose arXiv, ACL Anthology,
OpenReview or proceedings page was actually opened. About 190 entries in total. Limits you should know before citing anything:

- Most entries were checked at abstract level through a page-summarising fetch tool. **Re-read every number against the PDF before it goes into the paper.**
- Venue is given only where the page stated it; otherwise the entry says preprint. Each area has a "Could not verify" list.
- "No work found" means a handful of English web queries (listed under each "Gaps" heading) returned nothing. It is not proof of absence. A targeted re-search in the week before submission is in the timeline.

## 1. What the literature says, in six points

1. **Data selection for agent trajectories is no longer new.** Weasel (ICML 2026, arXiv 2605.20291) selects trajectory steps by importance plus diversity and reports beating full-data fine-tuning with about 19% of AgentTrek on WebArena-Lite. It is web and accessibility-tree based; its score uses goal–page-state similarity, not the instruction–action relation or history. Agreement-based filtering of human mobile data is already used as a pipeline step (GUI-Libra, preprint: 170K → 81K steps including AndroidControl; ColorAgent, preprint) but without size-matched random controls.
2. **Random is the baseline to fear at small budgets.** COINCIDE (EMNLP 2024) reports all seven baselines below random at 20% of LLaVA-1.5 data; coverage-centric selection (ICLR 2023) and DeepCore (2022) explain this by loss of coverage; an interaction-aware influence preprint (2605.15675) reports additive influence below random on 6 of 7 tasks at 5%. Our own probe result (difficulty and diversity 15–35 points below random at 2–10%) is the expected pattern, not an anomaly.
3. **Relations between training examples are being formalised right now, by others, with stronger tools.** Interaction-aware influence (2605.15675), Tensor Network Datamodels, GRASP (EMNLP 2026) and second-order group influence (ICML 2020) define pairwise or group terms from gradient geometry. None values *known* contrast or paraphrase groups, but a "relational utility" paper would be judged against this line, and ours currently has a negative result.
4. **Nobody was found measuring whether GUI navigation agents need the instruction.** Instruction-masked or blank-instruction controls exist for robot policies (LangForce; LIBERO-Plus; LangGap; LIBERO-CF) and show large vision-only shortcuts. No paper was found reporting AndroidControl, AITW, AitZ, GUI-Odyssey or Mind2Web action accuracy with the instruction removed. GUI evidence is indirect and evaluation-only (GUI-Primitives, EMNLP 2026: 497 same-screenshot minimal pairs; GUI-Perturbed; MID-Bench).
5. **Nobody was found measuring which steps need history, or crossing history with instruction granularity.** Reported history gains are all under goal-level instructions (+3.5 to +10 points: SimpAgent, CoCo-Agent, GUI-Odyssey, AitZ, HiconAgent). HiconAgent (CVPR 2026) says different samples have different optimal history lengths, qualitatively. No per-step labelling, no selection or weighting by need for context, and no decomposition of the 13–19 point high-level/low-level gap on AndroidControl was found.
6. **Per-example instruction dependence has been defined but not used for data.** LangForce defines a per-sample pointwise mutual information between action and instruction against a vision-only prior and uses it as a loss term. DemInf (RSS 2025) selects robot demonstrations by state–action mutual information with no language term. The NLP lineage is partial-input baselines and ensemble debiasing (hypothesis-only NLI, VQA language priors), pointwise V-information, and dataset cartography. Using a nested partial-input measurement to characterise and budget GUI training data was not found.

## 2. Closest prior work to each candidate direction

| Candidate direction | Closest work found | What it does | What is left open |
|---|---|---|---|
| Alignment score as data value | GUI-Libra (preprint, arXiv 2602.22190); HATS (CVPR 2026, 2603.12138); "Efficient training pipeline for reasoning GUI agents" (ICLR 2026 workshop, 2511.08172); CLIP-score filtering line | Filter by model–label agreement or instruction–execution alignment | Controlled budget curves against random on human mobile data. Low novelty: the mechanism is already in use |
| Selection for GUI trajectories | Weasel (ICML 2026, 2605.20291) | Importance + diversity over steps | Mobile screenshots; signals based on instruction or history dependence |
| Relational utility | Interaction-aware influence (preprint, 2605.15675); TSS/TSS++ (preprint, 2602.03103); D2 Pruning; GRASP (EMNLP 2026) | Pairwise/group terms from gradients; contrast of true vs alternative instruction for one input | Valuing known sibling groups jointly. Open, but crowded and our evidence is negative |
| Instruction dependence | LangForce (2601.15197, ICML 2026 per its arXiv comment, not independently confirmed); LIBERO-Plus; LangGap; GUI-Primitives (EMNLP 2026) | Vision-only vs language-conditioned policies in robotics; minimal-pair evaluation for GUI grounding | Any instruction-blind measurement on GUI navigation data; per-step use for data budgeting |
| History dependence | HiconAgent (CVPR 2026); SimpAgent (ICCV 2025); AitZ (EMNLP Findings 2024); keyframe-focused imitation (ICML 2021) | History compression and ablations under goal-level instructions; up-weighting action change-points | Which steps need history; history × granularity; selection by need for context |
| Trajectory valuation | CUPID (CoRL 2025); QoQ (ICRA 2026); DemInf (RSS 2025); Demo-SCORE (RSS 2025) | Influence or mutual-information scores per robot demonstration | GUI analogue; multi-valid-action steps bias loss-based influence |

URLs for every row are in the area tables below.

## 3. Consequences for our project

- A paper whose claim is "we select GUI data better" will be read against Weasel and against random, and our only evidence so far is that random wins.
- A paper whose claim is "here is what each GUI step actually depends on, measured without annotation, and here is what that implies for training budgets" sits in three gaps at once (points 4, 5, 6) and has pilot evidence from our own data. This is the basis of the recommendation in `recommended_paper_proposal.md`.
- Label noise in AndroidControl is asserted at about 20% (GUI-Libra) and 30% or more (AndroidControl-Curated, 2510.18488, internally inconsistent), both second-hand and evaluation-side. No human-audited clean training split was found, so "alignment predicts annotation quality" cannot be validated against existing labels.

---


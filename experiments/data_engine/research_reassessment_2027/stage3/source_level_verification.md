# Source-level verification of the ten most relevant papers

28 November 2026. I downloaded the arXiv HTML of each paper directly from arxiv.org (no proxy, no mirror) and read the passages and tables below myself. This checks the claims the earlier audit (`next_stage/research_novelty_audit.md`) rests on; it is not a full re-read of every section of every paper. Quotes are verbatim from the HTML text.

## Result

**The audit's central claims hold for all ten papers.** Three statements in earlier files of ours need correcting (listed at the end). Nothing found makes our position stronger; one finding makes it weaker (the dose-response idea has a direct precedent).

## What each paper says, as read

| # | Paper | What I read | Verdict on the audit's claim |
|---|---|---|---|
| 1 | **GUIOdyssey** (arXiv 2406.08451v2, 1 Aug 2025) | Sec. 10.3: "models trained on high-level instructions exhibit significantly better transferability across different levels of instruction granularity compared to those trained on low-level instructions." Table 8, AMS on the random split. Tested on high-level: trained high-level 75.79, trained low-level 29.39, trained both 78.96. Tested on low-level: 71.26, 86.88, 88.84. | Confirmed, with the table orientation settled: columns are training, rows are testing. |
| 1b | same, Sec. 8.3 | "For each step within an episode, we provide GPT-4o with the high-level instruction corresponding to the episode, along with the action and screenshot associated with the current step." | Confirmed: step instructions were generated with the true action in view. |
| 2 | **Agent-ScanKit** (2510.00496v3) | Abstract: five benchmarks, 18 agents. Sec. 4.2: instruction substitution "g′=g̃ that g̃≠g. If g′ can be disregarded, ΔP should remain small". Sec. 4.3: a visual shortcut is "the model relying solely on the current screen"; an action shortcut "relies exclusively on the atomic instruction". Table 3 covers Scroll, Wait, Press, Complete for nine models. | Confirmed. It removes and substitutes instructions on public agents and reads the result as a change in accuracy. It does not score whether the substituted instruction was carried out. |
| 3 | **Information Abundance Paradox** (2608.12218) | Defines "context addiction, where a model trained with informative context performs well when useful context is available but deteriorates when that context is absent or misleading." LoRA on Qwen3 at five sizes; training varies the number of target-domain documents k ∈ {0, 4, 8}; evaluation under supporting, conflicting and no context, with an untuned column. Example read from the table (Qwen3-0.6B, Law, evaluated with no context): untuned 15.3; trained with no context 25.7; k = 0: 17.5; k = 4: 14.2; k = 8: 13.7. | Confirmed, and stronger than I had registered: it already has a graded dose in how informative the training context is, a never-had-context reference and an untuned reference. |
| 4 | **McKinzie et al., On Robustness in Multimodal Learning** (2304.04385) | Defines "Missing at Test", "Added at Test" and "Transferability", and metrics "focusing on both average and worst-case performance across training and evaluation setups"; AudioSet, Kinetics-400, ImageNet-Captions. | Confirmed. |
| 5 | **Do GUI Agents Know When Not to Act?** (ConflictGUI, 2609.03438v1) | Benchmark of instruction-internal and instruction–GUI conflicts; reports success and false-execution rates for public agents. In the table I read, vanilla agents falsely execute in about 67–83% of conflict cases. | Confirmed. Conflict handling in GUI agents is an existing topic; training input is not varied. |
| 6 | **ScaleTrack** (2505.00416) | Table 5, train–test format of previous actions on AndroidControl-High, success rate: Action–Action 77.4, Instruction–Instruction 76.1, Instruction–Action 66.7, Action–Instruction 68.3. | Confirmed: a format mismatch with the information kept costs 8–11 points there. |
| 7 | **AndroidControl** (2406.03679) | Appendix E.2 and the Table 11 caption: one model per instruction configuration, evaluated per instruction level. | Confirmed as far as read. I did not re-read the individual cells, so "the two cross cells are empty" remains the audit's reading. |
| 8 | **O'Connor and Andreas** (2106.08367) | Compares "train+eval" and "eval-only" ablation paradigms. | Confirmed: the design that separates lost information from train–test mismatch exists (for language models). |
| 9 | **Sui et al., Do More Modalities Always Help?** (2610.04792) | "degradation is not only a consequence of removing input information, but is also associated with internal cross-modal dependencies formed during multimodal training." | Confirmed. |
| 10 | **Hu et al.** (2606.06428) | "no/full consistently outperforms full/no (e.g., En→Kal: 0.28 vs. 0.17). This shows that test-time context availability is the dominant factor: even a model trained with RL that never saw retrieval during training can exploit it at inference." | Confirmed. |

## Corrections to our own earlier files

1. `cross_condition/novelty_check.md` and my summaries said Agent-ScanKit covers "nine" agents. Its abstract says 18 agents on five benchmarks; nine appear in the structure-probe table.
2. `literature_correction_v2_20261126.md` described GUIOdyssey's Table 8 correctly, but one helper summary in between had it transposed. The orientation above is the one to cite.
3. `next_stage/revised_hypotheses.md` presents the dose-response as the test that would make H1′ new. The Information Abundance Paradox already runs a dose (k = 0, 4, 8) on training-context informativeness in text question answering. Our dose-response would be a transfer of that design to an agent, not a new design.

## What this means for the four revised hypotheses

| Hypothesis | Closest verified precedent | What would still be ours |
|---|---|---|
| H1 context determinacy predicts dependency | Information Abundance Paradox (dose in training-context informativeness; text QA; fallback is parametric memory) | The agent case, where the fallback is perception; determinacy measured per context field and per action; a field (goal + history) that produces no dependency |
| H2 missing information versus format shift | O'Connor and Andreas (design); ScaleTrack (format mismatch is costly in GUI agents); Sui et al. (degradation is more than lost information) | The three-way separation on one set of controlled GUI checkpoints |
| H3 conflict handling changes with training input | Agent-ScanKit (substitution, accuracy only, public agents); ConflictGUI (false execution, public agents) | Training input controlled; scoring of whether the conflicting instruction was carried out, with arguments; the learned "wait" response |
| H4 substitutability predicted by redundancy | AndroidControl appendix (per-action value of step instructions); GUIOdyssey Table 8 (aggregate transfer) | Per-action recovery tied to an audit of what each text field contains |

None of H1–H4 can be claimed as a first observation of dependency or of train–test asymmetry. What is distinctive is narrower than the previous proposal assumed, mainly because of item 3.

## Not verified

- I read targeted passages, not whole papers. Anything the audit says about these ten that is not in the table above is still the audit's reading.
- The other 88 papers in `related_work_matrix.csv` were not re-opened.
- aclanthology.org, openaccess.thecvf.com and huggingface.co are not reachable from this server without a proxy, so venue pages were not checked. Venues are as stated on arXiv.

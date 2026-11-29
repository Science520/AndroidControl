# Targeted prior-work search for the claims we intend to make

28 November 2026. This adds to `source_level_verification.md` (ten papers read earlier today) and does not replace it.

## How this was done, and what was verified

1. A delegated reader searched the web for each intended claim and each candidate method and returned about 60 leads with links.
2. I then fetched the ten most relevant new papers from arxiv.org myself, over a direct connection with the proxy disabled, and read the abstract of each. For six I also read the passages that bear on our claims in the full text.
3. Anything marked "lead only" below comes from the search and was **not** opened by me. Treat it as a pointer, not as a verified statement.

Two things the search reported that I could not confirm at the source and therefore do not use: a figure of "36.3% against 20.0%" for Mini-BEHAVIOR-Gran, and the phrase attributed to HalluClear that specialists act "as if the low-level instruction were non-existent". HalluClear's taxonomy does include a category for agents that disregard step-level instructions.

Not reachable from this server without a proxy: aclanthology.org, openaccess.thecvf.com, huggingface.co. Venues are as stated on arXiv.

## What I read at the source

| Paper | What it does | Passage read | Bearing on us |
|---|---|---|---|
| **Mini-BEHAVIOR-Gran** (2604.17019) | Trains embodied grid-world agents on fine, medium, coarse or mixed instruction granularity; tests across granularities and with language removed | "When full instructions are removed entirely, fine-trained policies suffer a severe drop, whereas coarse-trained policies show a much smaller gap"; "Transfer is asymmetric"; coarse-trained policies "develop shallow grounding" | **The closest precedent for our central observation** (step-instruction training creates dependency, goal-level training does not), in a synthetic embodied setting. It also explains the pattern by how predictable the instruction is from vision. It has no model trained without language as a reference and no wrong instructions. |
| **LangForce** (2601.15197, ICML 2026) | Robot policies; "Information Collapse": instructions predictable from vision, so the policy ignores language. Dual branch with a vision-only prior and a language-conditioned posterior, trained to maximise the pointwise mutual information between action and instruction | abstract and Sec. 1 | The mirror image of our case. There the shortcut is vision and language is ignored; here the shortcut is the step instruction and the screen is ignored. A method that contrasts a screenshot-only branch with a context-conditioned one would be this idea turned around. |
| **CAG, "When Vision Overrides Language"** (2602.17659, CoRL 2026) | Counterfactual instructions on the same scene; inference-time guidance between a language-conditioned and a language-free branch | "dropout-based training … performs poorly on VLAs: language dropout weakens its conditioning, leading to severe degradation toward vision-dominated behaviors" | A published **negative result for dropout training** in a neighbouring field. Our mix50 run is a direct test of whether the same happens for GUI agents. |
| **ConflictGUI** (2609.03438), Appendix C.2 | LoRA fine-tuning of Qwen3-VL-8B on 3,200 samples (1,600 feasible, 800 + 800 conflict), compared with their inference-time method | Table 11: feasible 71.6, instruction-internal conflict 88.9, instruction–GUI conflict 48.6; Table 12: weaker transfer than the inference-time method (52.3 against 86.2) | **Conflict-aware fine-tuning of a GUI agent already exists as a baseline**, with termination as the target. It is weak on instruction–screen conflicts and transfers poorly. |
| **JEDI** (2505.13227) | Grounding data at scale, including refusal examples built by pairing instructions with unrelated screenshots | "refusal" is one of five capability categories of their benchmark (54 samples) | Mismatched instruction–screenshot pairs as training data already exist for grounding. |
| **HalluClear** (2604.17284) | Hallucination taxonomy and post-training for GUI agents; evaluated on AndroidControl and GUI-Odyssey, low and high | category "RH.1 Instruction: the agent explicitly disregards or fails to execute low-level, step-specific instructions" | Reports the opposite failure from ours (ignoring a correct step instruction). Our wrong-instruction result has to be stated as "follows the instruction's action type", not as "always obeys". |
| **Instruction Tuning with and without Context** (2506.15480) | LLMs tuned with or without context | abstract: context-trained models "depend more on the provided context"; "maintaining separate context-augmented and context-free models and routing inputs between them yields more robust overall performance than training a single mixed model" | A second precedent for the dependency, and a claim that **mixing is worse than routing**. Our mix50 result bears on this directly. |
| **Yoran et al.** (2310.01558) | Fine-tunes retrieval-augmented LMs on "a mix of relevant and irrelevant contexts" | abstract: "even 1,000 examples suffice" | Mixing wrong context into fine-tuning is standard for language models. A GUI version is a transfer. |
| **ECoT-Lite** (2505.08243) | Robot reasoning with lighter recipes | abstract only; the reasoning-dropout detail is from the search | Dropping auxiliary text in training is an established recipe. |
| **UI-Mate** (2608.15930) | GUI agent with in-context demonstrations | abstract only | Not close. |

## Leads only (not opened by me)

Evaluation of public agents under infeasible or contradictory instructions: BLIND-ACT (2510.01670), "Do GUI Agents Believe Their Eyes?" (2607.04334), VenusBench-Mobile (2604.06182). Format robustness of fine-tuned language models: "When Punctuation Matters" (2508.11383), ALERT (2212.08286), SELF-GUIDE (2407.12874). Dropout or mixed-reasoning recipes for agents: ERVLA (2606.03784), GUI-Libra (2602.22190), Aguvis (2412.04454). Wrong-context training elsewhere: KAFT (2211.05110), 2406.18134, CAST (2508.13446), VLN-NF (2604.10533). Debiasing by a second branch: APT (2606.12366), RUBi (1906.10169), 2505.19616, RoboFollow (2609.25636). Redundancy analyses: 2605.08145.

The search found **no** GUI-agent paper that (a) uses a model trained without the context as a reference to split lost information from learned dependency, (b) separates a change of layout from a removal of content in a fine-tuned agent, or (c) trains with instruction or history dropout and tests missing-context robustness. Absence in a search is weak evidence.

## Component by component

| Research component | Closest prior work | What is already known | Our actual difference | Evidence needed |
|---|---|---|---|---|
| Training on fine-grained instructions creates dependency; coarse training does not | Mini-BEHAVIOR-Gran; GUIOdyssey Table 8; Information Abundance Paradox; 2506.15480 | The asymmetry, in grid-world agents, in GUI agents (aggregate table only) and in language models | Real GUI data with a pretrained VLM; a screenshot-only model as reference, so the loss splits into information nobody has and what training cost; per-action localisation | mix50 and lowlevel; a second dataset |
| Missing information versus prompt format | O'Connor and Andreas (design); ScaleTrack (format mismatch costs 8–11 points when the wording changes) | Each in isolation | Both on the same controlled checkpoints: layout 0–3 points, content 35–74 | Done on one dataset; more layouts would help |
| Behaviour under a wrong instruction, as a function of training input | Agent-ScanKit, ConflictGUI, BLIND-ACT (public agents); ConflictGUI App. C.2 and JEDI (training *on* conflict data) | Agents over-comply; training on conflict data helps unevenly | How *ordinary* training input shapes it: a model never trained on instructions still follows them; instruction training adds a "wait" default; whether a correct goal protects (lowlevel) | lowlevel conflict cells; second dataset |
| Substitution predicted from redundancy | Mini-BEHAVIOR-Gran (predictability of language from vision); LangForce; AndroidControl appendix | Redundancy between modalities explains shortcuts | Field-to-field redundancy inside the text context, tested at the step level | Pre-registered test (`h4_preregistration.md`); GUIOdyssey typing split |
| Context dropout as a remedy | CAG (negative result for robots), ECoT-Lite, 2506.15480 (mixing worse than routing) | Mixed evidence outside GUI agents | A controlled test for a GUI agent, with matched specialists as the yardstick | mix50 now; a multi-condition model later |
| Conflict-aware training | ConflictGUI App. C.2, JEDI, Yoran et al., KAFT | Works in language models; weak and poorly transferring for GUI agents | Supervising the fallback action from goal and history rather than a refusal; measuring the cost to correct-instruction use | Not yet run |
| A branch without the context as a debiasing prior | LangForce, CAG, APT, RUBi | Established for the vision shortcut | Would be the reverse direction (text shortcut) | Not planned as the primary method |

## What cannot be claimed

- That training-induced context dependency, or train–test context asymmetry, is first observed here.
- That context dropout or wrong-context mixing is a new method.
- That GUI agents "obey" wrong instructions as a general fact: HalluClear documents the opposite failure in specialist agents.

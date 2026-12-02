# Human–AI agreement: Stage 4, 2026-12-02

The frozen human review contains 24 submitted annotations from reviewer ID 1 and no drafts. Twenty-three tasks were previously exposed to Codex preannotations; this is human-verified AI-assisted review, not unassisted independent human annotation. Claude Opus 5.5 independently reviewed only the masked screenshots, goals and previous actions in fresh tool-restricted sessions. All 24 English AI records passed schema and runtime model verification. Neither original review was overwritten.

## Taxonomy and agreement

Human labels use four categories; Claude uses the requested five-category rubric. Native labels are retained in the confusion matrix. Literal equality across these vocabularies is not a meaningful agreement statistic. The preregistered primary coarsening treats human unique_action_identifiable and AI sufficient as supported, and all other values as not_clearly_supported. This loses distinctions between ambiguity, missing information, and unassessable inputs.

- Exact agreement on that binary coarsening: 17/24 (70.8%).
- Descriptive Cohen's kappa: 0.2632; task-bootstrap 95% percentile interval [0.0, 0.6]. 10,000 draws; 0 undefined draws excluded and explicitly counted.
- Secondary direct-label-pair agreement: 15/20 evaluable human labels. Only unique_action_identifiable→sufficient and insufficient_information→insufficient have direct mappings; remaining human categories are excluded from this secondary rate.

| Human native category | Tasks | Coarsened agreements |
|---|---:|---:|
| unique_action_identifiable | 15 | 15 |
| multiple_valid_actions | 3 | 1 |
| insufficient_information | 5 | 1 |
| uncertain | 1 | 0 |

## Native confusion matrix

| Human \ AI | sufficient | partially_sufficient | insufficient | ambiguous | not_assessable |
|---|---:|---:|---:|---:|---:|
| unique_action_identifiable | 15 | 0 | 0 | 0 | 0 |
| multiple_valid_actions | 2 | 1 | 0 | 0 | 0 |
| insufficient_information | 4 | 1 | 0 | 0 | 0 |
| uncertain | 1 | 0 | 0 | 0 | 0 |

## Confidence and uncertainty

Human-high-confidence binary disagreements: [523, 528, 531, 535, 537, 538, 541].
AI-high-confidence binary disagreements: [523, 531, 535, 537, 538, 541].
Both uncertain under the declared criterion (each has non-supported label or confidence below high): [522, 528, 532, 540].

## Evidence and action review

The following are analyst-identified differences requiring inspection, not final adjudications. They include scope differences and different preferred actions even where coarsened labels agree. Narrative wording differences alone are not treated as errors.

| Task | Difference |
|---|---|
| 523 | Both suggest searching for Olivier Dupont in To. Human marks insufficient because no email/contact is established; AI marks sufficient and relies on name-based contact suggestions. Whether contacts exist or resolve the correct person is not shown. A defensible search step is different from a verified recipient. |
| 528 | Both suggest the settings gear, but human retains uncertain because device connectivity is not visible. AI labels sufficient based on the likely location of device options; its own explanation admits that this menu path is unconfirmed. Plausible exploration must be distinguished from evidenced task functionality. |
| 531 | Both prefer typing d. Human counts typing, Continue, and the hint control as multiple valid paths; AI acknowledges alternatives but considers d clearly preferred. This is partly a rubric mismatch: the AI definition of sufficient explicitly permits a preferred action without strict uniqueness. The claimed feedback behavior of Continue is not demonstrated by the static screenshot. |
| 532 | Human prefers dismissing the keyboard and locating the title setting, labeling insufficient. AI prefers tapping Simple, labeling partially_sufficient, while explicitly admitting Simple might denote alarm type rather than an editable title. Both are not_clearly_supported under the coarse mapping, but the recommended control and the missing evidence differ. |
| 535 | Both recommend OK at 01:30 PM. Human marks insufficient because the event date is hidden; AI says the hidden date does not change the immediate confirmation step. Adjudication should specify whether sufficiency concerns only the immediate action or verification of the whole requested event. |
| 537 | Both recommend OK at 11:00 PM. Human emphasizes incomplete visibility of description/date and the need to check them; AI treats the displayed date/time as sufficient for this local step. The complete description and final saved reminder cannot be verified from this screenshot. |
| 538 | Both prefer typing 98107. Human counts setting Distance first as another valid order; AI acknowledges that order but treats the currently focused field as a clearly preferred next action. This is not a disagreement about which zip code to enter. |
| 540 | Human preserves the warning that actual weight is unknown and mentions OK or Cancel as alternatives. AI prefers confirming 160.9 lb and says any reasonable value should work to continue setup. Progressing setup does not establish factual correctness of personal data; accepting or replacing an unverified weight requires explicit human resolution. Both coarse labels are not_clearly_supported despite this substantive evidence difference. |
| 541 | Both recommend Rename, but human marks insufficient because the edited document is not conclusively identified. AI asserts that Greenwood is being edited and that prior clicks opened its menu. The supplied history contains coordinates rather than named controls; this semantic reconstruction should be treated as an inference rather than confirmed identity. |

There are 9 unresolved adjudication candidates (union of coarsened label disputes and the evidence/action differences listed above). Every entry preserves both original records; final human decisions and adjudication reasons remain null, and eligibility for recovery training remains false.

## Interpretation and status

The seven coarsened label disagreements still have overlapping immediate-action proposals. Much of the disagreement concerns scope or strict uniqueness versus a clearly preferred action: the original AI sufficient definition explicitly allows the latter, whereas the human unique_action_identifiable label suggests a stricter requirement. Consequently the coarsened metric is not a pure measure of disagreement under an identical rubric. Historical CODEX AI PREANNOTATION - UNREVIEWED prefixes were preserved verbatim in submitted human records; completion was verified from submitted annotation records and human-added notes, not inferred from that historical text. This is Human–AI agreement, not inter-human annotator reliability. AI judgments are not independent human ground truth. Cohen’s kappa does not establish correctness. Twenty-four tasks are too few for strong general reliability claims, and prior Codex exposure further limits independence of the human side. The coarse label agreement also does not imply action-level agreement.

- Human review: completed and frozen.
- AI review: completed and sealed.
- Agreement analysis: completed.
- Final disagreements adjudicated: no.
- Samples newly admitted to recovery training by this workflow: 0.

See paired_review_comparison.csv for all 24 native labels, confidences, proposed actions and evidence; human_ai_adjudication.jsonl contains the preserved dispute records.

# Review guide — Project 12 (schema v2)

**Project 12 — "ACL 2027 · AC relational candidates v2 · 20261120"**
http://127.0.0.1:8081/projects/12/data/ (local 8081 → server 8080 tunnel)
Ok / PM example: http://127.0.0.1:8081/projects/12/data/?task=358

Same 160 machine candidates as Project 11. Nothing is pre-approved or pre-selected.

## What you see

- **A** — the exact source instruction on this screenshot. **B** — the exact instruction of the partner record.
- **Original screenshot** — unchanged. This is the only image you draw on.
- **Proposal copy** — blue = window at A's recorded action point; orange = where B's action point lands. These are machine proposals. They never change, whatever you answer or draw. Their pixel coordinates are printed under the image.
- **Partner's own screenshot** — where B was actually given.

## Two separate judgements per box

**Target correctness** asks *which element* the box identifies. **Geometry** asks *how well the rectangle fits it*. Answer both, for A and for B. One does not replace the other.

### Target correctness (questions 2 and 4)

| Choose | When |
|---|---|
| `correct_tight` | The box is on the intended target and fits it closely |
| `correct_but_overinclusive` | The intended target is inside, with unnecessary surrounding content (labels, padding, background) |
| `correct_but_underinclusive` | The box overlaps the intended target but leaves a meaningful part outside |
| `correct_but_contains_multiple_controls` | The intended target is inside **and** so is at least one other control that could be tapped on its own |
| `wrong_target` | The box is on a different UI element |
| `target_not_on_this_screen` | The intended target does not appear on this screenshot |
| `no_single_target` | Scroll, type, back, wait and similar, or no box was proposed |
| `uncertain` | You cannot tell which control is meant |

### Geometry (questions 3 and 5)

`tight` · `slightly_loose` (small margin, nothing else inside) · `overinclusive` · `underinclusive` · `severely_misaligned` · `not_assessable` (no box, no single target, or identity unclear).

### Rules

1. A box can contain the correct target and still be too large. That is a `correct_but_…` answer, not `correct_tight` and not `wrong_target`.
2. A box can overlap the target without covering enough of it: `correct_but_underinclusive`.
3. Two adjacent controls inside one box are not one correctly localized target: `correct_but_contains_multiple_controls`.
4. A rectangle marks an apparent visual target. It is not a verified executable click region, and a corrected box will not be treated as one.
5. If a control's identity is unclear, choose `uncertain`.
6. Do not infer how the app behaves from a static screenshot.

### Worked example (task 358)

A: "click on the Ok button". B: "select the pm". The orange box covers PM but also AM and the minute digits. AM is tappable on its own, so:

- Question 2: `correct_but_overinclusive` and `correct_but_contains_multiple_controls` both describe this box. **Open point for you to settle:** the form is single-choice, so decide once which takes precedence when both apply, and apply it throughout;
- Question 3: `overinclusive`;
- draw a tight **B_human_corrected** rectangle around "PM" on the original screenshot.

## Drawing corrected boxes

Select **A_human_corrected** or **B_human_corrected**, then drag on the **original** screenshot. Draw one whenever a machine box is not tight and the target is visible. At most one rectangle per side. Leave it out for `target_not_on_this_screen`, `no_single_target` and `uncertain`.

## Remaining questions

1. **Relationship** between A and B on the original screenshot (unchanged from Project 11).
6. **Decision:** approve relation · reject · needs second review. Approval concerns the relation; box quality is recorded separately and does not block or grant approval by itself.

## What gets stored

Per submitted annotation: both original machine boxes, your corrected boxes (separate fields, original pixels), screenshot SHA-256, original image size, your account, timestamps, both target decisions and both geometry decisions. `export_normalize.py` flattens an export into that record.

## Your Project 11 draft

Project 11 still holds your unsaved draft on its task 198 (two rectangles and one relation choice). It was not moved or altered. Drafts cannot be transferred between projects, so that one task needs redoing in Project 12 (task 358).

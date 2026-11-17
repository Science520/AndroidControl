# Prospective review instructions

Use the new prospective project only. This is not Project 7 and does not modify any earlier review. No predictions are shown. Read the exact instruction above each original screenshot; preserve its wording, capitalization and whitespace.

1. Select **visual_target_region** (blue). If the intended visible control is unambiguous, draw exactly one tight rectangle around it. Keep foreground/background controls distinct. Do not expand the box to a parent row merely because the row may be clickable.
2. **verified_action_region** (green) is optional. Do not draw it from the screenshot, a clickable parent, or assumptions about Android. Only draw a region when independent exact-state/version evidence proves both its intended effect and the full extent. Every green rectangle needs its own evidence record. If the hit area has holes or separately active children, use independently supported disjoint regions, not one enclosing box.
3. Choose **region_status**: visually_identified (identity clear, interaction unverified), interaction_verified (at least one independently supported action region), ambiguous (describe the uncertainty), or not_testable (matching replay/implementation evidence unavailable).
4. Choose **functional_coverage**: normally **not_assessed** when no independently verified functional region exists. Partial means verified subsets only; complete requires evidence that all admissible intended-control click regions are represented. Lack of functional evidence does not prevent approving a clear visual target.
5. Choose **approved**, **rejected**, or **needs_context**. Approvals require exactly one blue box. If visible identity is uncertain, choose needs_context/rejected; do not guess or draw invented targets. In notes explain identity, uncertainty, repeated/near-duplicate screens, and any reason for rejection.
6. Choose the human contrast category: object, function, attribute, spatial, condition, or other_or_not_applicable. Do not force a contrast to satisfy a coverage gate.
7. Click **Submit** for every task under your own account. Drafts do not count. Do not create a second annotation to fix a first; revise the existing submission before predictions, retaining native provenance.

If no independent interaction evidence is available, the normal path is: one blue visual box, no green region, visually_identified or not_testable, not_assessed, contrast, notes, approved. This is valid visual-only review.

## Optional action-region evidence

For a green rectangle, select that region and paste one JSON object into the per-region interaction_evidence field. Structure is `{"control_identity":"...","evidence":[...]}`. Each evidence object follows clickable_region_schema.json: evidence_id, kind, capture_identity, before_image_sha256, artifacts (path and SHA256), observed_result, supports_intended_action=true, extent_basis, extent_justification, reviewer. Evidence artifacts must be placed in this prospective package (e.g. human_review/evidence/) before validation; record their exact hashes. A missing artifact, changed screenshot, or point_only extent cannot certify a green rectangle. Do not paste credentials or use hypothetical evidence. Evidence quality needs human verification beyond software structural checks.

An actual recorded source tap can support a point-only claim; it must not be inflated into a rectangle. The optional schema is deliberately stricter than an accessibility bounding box. If matching evidence is unavailable, leave green regions empty.

## After review

Export the full Label Studio JSON including task data, annotations, completed_by, created_at and updated_at. Do not export only CSV or coordinates. Tell the assistant when submissions are complete; a fresh read-only server export and validation will then be performed. No inference starts automatically. The post-export validator enforces box counts and conditional evidence requirements that the browser UI cannot enforce. The full acceptance policy is prospective_grounding_protocol.md; it is frozen before predictions. Rejected/needs_context examples will be reported, not replaced after predictions.

# Separate development review

Create a NEW Label Studio project, apply label_config.xml, then import label_studio_tasks.json. Existing remote local-file serving resolves the original screenshots. Do not import into Projects 1–6. This package has not been imported automatically and has no submitted reviews.

For each screenshot, assess the exact current instruction without a source action/tree or predictions. Draw exactly one tight target rectangle if unambiguous, explicitly approve or reject/needs_context, and classify the contrast (other/not applicable is allowed). Reject ambiguous/nonvisible targets; do not guess. Submit with your normal reviewer identity. Export JSON including submissions, annotator identity and timestamps for validation. Review consistency and image/instruction hashes must pass before any inference. Rectangle percentages must be converted with the original image dimensions; no automatic approvals.

These are ten real source candidates from ten episodes excluded from ALL twenty pilot episodes/duplicate clusters. Selection was sorted by group ID, one per episode, without predictions or target labels. App identities are mostly unknown: app and contrast diversity are not established. If coverage is inadequate, collect further reviewed examples. The original synthetic OPEN/SAVE fixtures are excluded.

# Review the ten development candidates

Open http://127.0.0.1:8081/projects/7/data/ with the existing remote login and VS Code forwarding local 8081 to remote 8080. The Mac local service remains on 8080.

1. Open each of the ten tasks. Read the exact instruction above the original screenshot.
2. If the target is visible and unambiguous, select target and draw exactly one tight rectangle. Choose approved. The supplied schema does not prevent extra rectangles: delete accidental extras before submitting.
3. If unsuitable or ambiguous, choose rejected or needs_context; do not guess a target. A rectangle is not required for these decisions.
4. Choose object, function, attribute, spatial, condition, or other_or_not_applicable. Use notes for uncertainty. Do not force a contrast category that does not apply.
5. Click Submit for every task, using your own existing account. Do not merely leave a draft. Native Label Studio records annotator identity and submission timestamps.
6. Confirm all ten tasks show submitted annotations. In this project's Export menu choose JSON (the full Label Studio format), then export/download. Preserve the complete annotations, completed_by, created_at and updated_at fields, not only task data or CSV.

If this Label Studio version exports through an Export snapshot dialog, create a snapshot and download its JSON format. Keep the original export unchanged. After you confirm completion, an authenticated server-side JSON export can be saved under a new timestamped run directory, without copying credentials into a shell command.

Review validation will check ten submitted decisions, your identity/timestamps, unchanged image/instruction hashes, exactly one valid rectangle for each approved task, and valid contrast choices. This is a separate development review, not a repeat of Project 6. No automatic approval or inference will occur before your reviews.

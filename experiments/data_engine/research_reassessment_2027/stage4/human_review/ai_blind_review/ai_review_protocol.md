# Independent Human–AI review protocol — preparation only

2026-12-01. Claude Code 2.1.325 is authenticated. An authenticated first-party models catalog returned `claude-opus-5-5`; the installed executable also recognizes that exact ID. Noninteractive --print, JSON output and JSON-schema flags are available. No generation was run; account execution/vision behavior still requires verification when the human-completion gate opens. Never substitute the configured default (claude-fable-5-2) or enable fallback.

## Current gate

The live Label Studio API returned exactly 13 projects, IDs 1–13, with no next page and no Stage 4 project. Both local database inventories agree. No Stage 4 human submissions can be certified. The user explicitly requested reporting absence, without creating a project or modifying Projects 1–13. Execution is blocked; no watcher or automatic review job has been launched.

## Prepared inputs

inputs/tasks.json contains a deterministic randomized order (seed 20261201), opaque IDs, screenshot filenames/hashes, episode goals and previous actions. Images preserve original bytes. inputs/reviewer_instruction.txt reproduces the user's exact instruction. response.schema.json rejects extra fields and constrains labels/confidence. No human export, original current-step instruction/action, target boxes, predictions or adjudication mapping was read into this package. Historical coordinates in supplied previous actions are retained because they are part of the human's allowed observed history, not target coordinates.

The inputs directory alone is the candidate AI workspace. Do not expose its parent directory to Claude: that contains preparation code and protocol metadata. Use a fresh session with no history or memory, disabled hooks/plugins/MCP, no shell/web tools and filesystem confinement to a copied input-only workspace. Safe mode plus restricted file access must be tested before use; merely setting a working directory is not an isolation boundary. Inject images directly or permit only confined image reads. No human file may be accessible. Use exact model ID, capture returned model metadata and reject mismatch; self-reported model names are not verification.

## Human gate and protected export

After a project is identified, verify exactly 24 source-matching tasks, one authoritative submitted annotation each, no unresolved drafts/cancellations, the sole primary reviewer's identity, parseable ordered timestamps, source contexts and screenshot hashes. Stop on multiple submissions rather than choosing by recency. Export to a separate protected location outside the blind workspace using exclusive creation, restrictive permissions and a SHA-256 receipt; make read-only. Preserve originals; filesystem read-only is not tamper-proof immutability. Do not inspect decision content for constructing AI prompts.

## Execution and comparison pending

Only after that gate: run independent per-task sessions, save raw responses and invocation metadata, validate without repairing failures, then seal all AI outputs before loading human decisions for comparison. Output JSONL files, run log and manifest must distinguish failures from completed decisions. These output files are not fabricated as completed reviews now.

The saved human form has four values (unique_action_identifiable, multiple_valid_actions, insufficient_information, uncertain); the requested AI rubric has five. Preserve native labels. Unique maps to sufficient and insufficient_information to insufficient; multiple_valid_actions can support an ambiguous interpretation, but does not uniquely distinguish partially_sufficient from ambiguous. Human uncertain does not distinguish ambiguous from not_assessable. Preregister an explicitly documented common coarsening before any comparison, report unharmonizable cases, and never silently manufacture five-way human labels. Do not modify historical submissions to repair taxonomy mismatch.

Report exact and category agreement, native-label cross-tabulation, high-confidence disagreements on each side, joint uncertainty and evidence-level disagreement requiring human adjudication. Compute descriptive Cohen's kappa only on an explicitly harmonized label space with coverage stated, using established sklearn/scipy and a task bootstrap; report undefined bootstrap draws rather than silently dropping them. This is Human–AI agreement, not inter-human reliability; AI is not human ground truth; kappa does not prove correctness; n=24 does not support broad reliability claims.

Each disputed record must retain both original judgments and disagreement type. Final human decision/reason remain null and recovery-training eligibility false until the user adjudicates. No majority voting or AI override. No GPU work, model training or changes to checkpoints/test data.

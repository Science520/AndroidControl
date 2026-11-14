# PROJECT.md

Running record of work done on this project. Append entries; preserve prior history.

## 2026-11-13 15:52 UTC
- **Work started:** Remote A100 requirements audit and preparation. Existing repository and research artifacts preserved.
- **Evidence:** Linux DSW container, four visible A100 80GB devices with active GPU usage and no visible nvidia-smi process rows. No GPU allocation or holder identity established yet; no processes stopped.
- **Gates:** Human self_review, verified source bindings, storage quota, and GPU ownership must be established before dependent phases.

## 2026-11-13 16:06 UTC
- **Completed:** Existing 40 tests pass in isolated Linux Python 3.12.12 / Label Studio 1.23.2 runtime; Mac environment unchanged. Pinned metadata verified for all four models; no weight transfers.
- **Changed:** Added source_reconciliation.py and integrated explicit historical/current source proof handling, human version decisions, rejection-change evidence, and collector enforcement. Added pinned resumable downloader with quota gate.
- **Reason:** Original advance workflow correctly refuses changed Project 1 sources; new lineage must preserve frozen originals and Project 5 decisions without rebasing human approval.
- **Status:** New workflow awaiting adversarial tests and real review-project creation. No approval, inference, training, or GPU process changes.

## 2026-11-13 16:12 UTC
- **Completed:** Created remote Project 6 with 20 unsubmitted self_review tasks in an isolated SQLite copy. Original Projects 1/5 unchanged; all 20 served screenshots match source hashes. Source-version choices and existing-rejection overrides are enforced by the collector.
- **Evidence:** 43 review/pilot tests and 4 downloader tests passed; all 7,374 original research file hashes unchanged. Current copy has 19 submitted and 1 rejected source; drift includes tasks 4,5,6,9,13, which is newer than the prior audit. No human approval was generated.
- **Outputs:** experiments/remote_a100/run-20261113T155301Z-cd719d; Project 6 at http://127.0.0.1:8080/projects/6/data/. Persistent service ac_prepare:review_service. Guarded post-review command and resource gates documented in OPERATIONS.md.
- **Remaining:** Twenty human review decisions, confirmed storage quota, designated GPU-holder identity/allocation, verified weight downloads, isolated inference/adapter smoke tests, real evaluation and subsequently reviewed training feasibility. Hypothesis untested; all model metrics N/A.

## 2026-11-13 16:17 UTC
- **Fixed:** Final real-data gate check exposed Label Studio's changing `created_ago` display text inside otherwise unchanged Project 5 API records. Reconciliation now compares stable fingerprints while retaining the exact original captured evidence; idempotent session recovery uses those same stable bindings.
- **Files:** src/androidcontrol_annotation/source_reconciliation.py; tests/test_source_reconciliation.py.
- **Validation:** Added a synthetic regression for display metadata changes versus actual annotation timestamp changes; final suite and real pending-review gate are being rechecked. No annotations or decisions changed.

## 2026-11-13 16:18 UTC
- **Result:** Final affected suite passes 44 tests, including volatile API metadata, actual edits, stale proofs, human decisions, and rejection protection; four downloader tests also passed. Earlier failure retained in execution log. Static snapshot sealing and real incomplete-review refusal are the final verification steps.

## 2026-11-13 16:18 UTC — verified handoff
- **Completed:** Real incomplete-review finalization correctly refused without a checkpoint write. Audit/dataset seals verified; 232 static artifact files captured and SHA256-verified; sealing exit 0. Review service remains at ac_prepare:review_service, PID 118656.
- **Final state:** 0 human-approved groups, 0 evaluated groups, no weight transfers, no inference/training, no GPU holders/processes changed. All ten recorded workload process identities remained present at resource verification. Task remains gated on personal review, quota, and designated GPU allocation; detailed report and commands are under experiments/remote_a100/run-20261113T155301Z-cd719d/.

## 2026-11-14 — remote Label Studio forwarded-origin repair
- **Verified:** Remote PID 118656, listener 127.0.0.1:8080, Label Studio 1.23.2; remote database integrity OK, original Project 6 exists with 20 tasks. Installed templates emit configured HOSTNAME in frontend/resource URLs; existing value incorrectly targets the Mac's port 8080.
- **Backup:** Consistent SQLite backup and owner-only launch/config/environment copies under experiments/remote_a100/port-fix-20261114T024955Z/private; backup integrity verified.
- **Changed:** service.py respects explicit LABEL_STUDIO_HOST while retaining cfg.url for internal bind/API calls; remote start_review.sh explicitly sets browser origin http://127.0.0.1:8081. Synthetic tests verify separate origins do not change listener/data/auth arguments. Remote-only restart pending read-only migration preflight.

## 2026-11-14 — verified remote host repair
- **Result:** Only remote PID 118656 was SIGTERM/restarted as PID 8888 in ac_prepare:review_service. Listener remains 127.0.0.1:8080; public host is 127.0.0.1:8081. Clinical and unrelated ac_prepare shell panes unchanged.
- **Validation:** Two targeted tests pass; normal CSRF-protected login and token/session whoami/project APIs pass; Project 6 retains 20 tasks and 0 submitted review annotations; all 20 screenshot hashes match. Every DB table identical immediately after restart; validation changes only normal login/activity timestamps. SQLite integrity, credentials and signing secret unchanged.
- **Evidence:** experiments/remote_a100/port-fix-20261114T024955Z/REPORT.md; consistent SQLite backup SHA256 d5020ef9c33a1ff2c34e4c243928cbe34ab89323480d026eaacdcbc015b506b4. Mac browser and VS Code forwarding are not directly inspectable here; no Mac command was run.
- **Private artifact protection:** Added port-fix-*/private/ to experiments/remote_a100/.gitignore and verified saved environments/credentials are ignored; private directory remains owner-only.

## 2026-11-14T03:56:01.572011+00:00 — completed-review finalization blocked
- **Attempt:** experiments/remote_a100/run-20261114T035128Z-cb64eb; official finish_review.py in ac_prepare, exit 1: No submitted working copy for this group.
- **Evidence:** All 20 self_reviews submitted, 0 drafts; all recorded approved, but 15 invalid source-version choices. Task 2 has no required new-evidence rejection override. Additional semantic/provenance errors in tasks 1, 4, 19. No decisions changed.
- **Preservation:** Consistent SQLite backup verified; Projects 1/5/6 fingerprints and latest checkpoint unchanged; all 20 screenshot hashes valid. No new canonical dataset, model download, inference, training, GPU process stop, or session stop. Detailed actionable report and logs preserved.

## 2026-11-14T04:34:01.658345+00:00 — corrected-review finalization retry
- **Attempt:** experiments/remote_a100/run-20261114T043207Z-64999e; official finish_review.py in ac_prepare exits 1 because edited content selects an unchanged source version.
- **Progress:** 19 approved and 1 rejected (Task 2); all approved content validators pass. Remaining source-version selections: originals 1, 4, 19 require manual_reconciliation; original 20 matches use_current_source. No other reviews require repetition based on this audit.
- **Preservation:** Verified consistent backup, unchanged Projects 1/5/6 and checkpoint pointer, all 20 screenshot hashes. No new canonical dataset, model download, metrics, training, GPU stop or session stop. Reports retain exact task links and corrections.

## 2026-11-14T04:48:49.210264+00:00 — finalization retry: one source selection remains
- **Attempt:** experiments/remote_a100/run-20261114T044622Z-e626a6; official finish_review.py in ac_prepare exits 1. Previously reported originals 1, 4, 19, 20 now pass. Original 5 / review 46 changed to use_current_source, but target_boxes differ; exact match to Project 5 working copy verified. Only this task requires use_submitted_working_copy and resubmission.
- **State:** 19 approved content checks pass; Task 2 rejected. All 20 screenshots and bindings verified; backup and SQLite integrity OK; Projects 1/5/6 and latest checkpoint unchanged. No new dataset, model downloads, inference, training, or GPU/session stops.

## 2026-11-14T04:59:02.038563+00:00 — canonical human review completed; model transfer quota-gated
- **Run:** experiments/remote_a100/run-20261114T045025Z-47df2e. Official finalization exits 0; checkpoint 6d37189251d73eaa51bd217f6f803b0a7525dfc0a2f108c7bddae7fa9dda36bb at /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/runtime/review/checkpoints/checkpoint-20261114T045045.504734Z-0a197b. 20 self_reviews: 19 approved, Task 2 rejected. All binding/content/screenshot checks passed for eligible groups; original Project 1/5/6 fingerprints unchanged.
- **Dataset:** sealed 19 groups / 76 instructions / 15 episodes; evaluator labels isolated, no episode/image split leakage. Source and dataset hashes independently verified; consistent SQLite backup retained.
- **Storage/models:** actual destination is GPFS, unlike overlay parent. Write permission and shared free space verified, but personal/group/fileset quota unavailable. Pinned public metadata for four models refreshed; no weights downloaded. Need 18,258,336,335 bytes remaining including reserve for Qwen 3B, 77,031,165,118 bytes for all four. Administrator quota evidence requested.
- **GPU/training:** no CUDA work or process/session stop; pre-existing ECHO holder suspension belongs to pancancer controller and remains unchanged. Small split diagnostics prepared for 3 seeds; unmatched image exposure blocks valid four-arm comparison. No training or metrics.
- **Reports:** REPORT.md, annotation_finalization_report.md, storage_report.md, model_download_manifest.json, model_verification_report.md, dataset_eligibility_report.md, training_status.md, GPU and inference-readiness reports, OPERATIONS.md. All artifacts append-only; no validation gate bypassed.

## 2026-11-14T05:11:41.122913+00:00 — holder lifecycle identification and preservation
- **Run:** experiments/remote_a100/holder-lifecycle-20261114T050646Z-89da2b; confirmed ECHO artificial-load parent 39703 and workers 39706–39709. All are already SIGSTOP-suspended by genuine pancancer controller 26041; exact PID/start-time ownership verified. Resource tracker 39705 preserved.
- **Preserved:** Genuine controller and workers 537/1471/1917/3295 remained uninterrupted. No holder/job signals, restarts, CUDA experiments or dummy processes. Terminating holders would break the active genuine controller's PID-bound restore path, so existing relationship remains untouched.
- **Evidence:** private 0700/0600 restoration argv/environment/config/log records, GPU initial/final measurements, classified processes, gpu_holder_lifecycle_report.md. Added holder-lifecycle-*/private/ Git ignore rule and science-only future cache configuration.
- **Gates:** User confirmed science storage location but supplied no remaining quota capacity; existing quota gate still blocks weights. Canonical 19-group/76-instruction dataset retained. No metrics/training.

## 2026-11-14 — authorized quota-unknown Qwen 3B download preparation
- **Policy update:** User explicitly superseded the unknown-quota stop: use writable Projects-HDD filesystem capacity/inodes, retain quota unknown, and stop on quota/space errors. All caches/temp files remain under science.
- **Implementation:** Existing download_models.py gains explicit --allow-unknown-quota mode, filesystem/write/inode checks with 10 GiB reserve, sequential resumable Hugging Face file transfers, wrapped ENOSPC/EDQUOT detection, and 15-second disk monitoring. Existing attested-quota mode remains default. Original script/tests preserved in run-20261114T052020Z-af85cf/code_before.
- **Validation:** Added meaningful storage/error/partial-preservation tests; test execution and Qwen-only transfer pending in ac_download. No GPU workloads or process signals.

## 2026-11-14 — downloader storage-test fixture correction
- First preparation attempt run-20261114T052020Z-af85cf stopped before any transfer: 7 tests passed, inode test mock omitted fields consumed by shutil.disk_usage. Failure log retained. Corrected the synthetic statvfs fixture; no production gate relaxed. New timestamped attempt run-20261114T052224Z-af207f reruns all eight tests before storage checks/transfer.

## 2026-11-14 — isolate inode-test dependencies
- Second test-only attempt run-20261114T052224Z-af207f retained: shared os.statvfs mock also affects shutil.disk_usage. Isolated the disk_usage mock from the inode mock. No production change or transfers before test success. Fresh attempt run-20261114T052322Z-f0eb5e.

## 2026-11-14 — storage gate passes; Hub config transfer diagnostic
- Eight downloader tests pass; real GPFS/write/inode/capacity gate passes with quota unknown. science usage ~8.41 GB; no existing weights overwritten. Qwen pinned transfer starts then stops with TypeError at config.json. Partial files and failed-run manifest/log preserved.
- Added URL-redacted exception messages and traceback frame locations (no locals/environments) so client compatibility can be diagnosed. New resumable attempt run-20261114T052504Z-8c2381.

## 2026-11-14 — supported uncompressed Hub transport
- Diagnosed shared Python HTTP client/Brotli incompatibility: Decompressor.decompress rejects output_buffer_limit. No storage failure. Added supported hf_hub_download header Accept-Encoding: identity; upstream SHA256/Git blob verification unchanged. No package/environment mutation. Retry run-20261114T052637Z-499086 preserves existing partials and reruns tests/gates.

## 2026-11-14T05:51:34.444786+00:00 — Qwen 3B transfer result
- **Run:** experiments/remote_a100/run-20261114T052637Z-499086; status qwen3b_verified, transfer exit 0. Actual writable GPFS capacity/inodes used under explicit quota-unknown policy; all caches/temp under science.
- **Model:** pinned Qwen2.5-VL-3B-Instruct revision 66285546d2b821cf421d4f5eb2576359d3770cd3; upstream LFS SHA256/Git blob and per-file SHA256 verification succeeded.
- **Remaining storage:** 92,159,940,231,168 shared available bytes; personal quota unknown. Other models not started pending Qwen loading smoke test. No CUDA workloads, process signals, model metrics or training. Reports/manifests and previous failed attempts preserved.

## 2026-11-14T05:59:08.903994+00:00 — Qwen evaluation prerequisite audit
- Run experiments/remote_a100/run-20261114T055758Z-04a2b4: canonical 19 groups / 76 instructions / 15 episodes revalidated with official collector; screenshot and all 13 model hashes passed.
- GPU gate blocks loading: all four GPUs assigned to genuine pancancer workers; no signals or holder changes. Separate inference environment not validated. No inference, metrics, extra model downloads or training.

## 2026-11-14 — isolated Qwen CPU environment preparation
- New append-only preparation directory experiments/remote_a100/qwen-env-20261114T075906Z. Installing pinned Python 3.12/CUDA-capable PyTorch/Transformers dependencies in its own venv; all GPU devices hidden during setup. Original environments unchanged.
- Prepared native Qwen adapter, strict JSON parser tests, development-only synthetic UI and CPU processor checks. Existing collector/evaluator reused; no canonical annotation or ground-truth edits. GPU scripts require explicit allocation and refuse occupied devices. Installation and tests pending in ac_eval.
- Correct model revision comes from verified manifest: 66285546d2b821cf421d4f5eb2576359d3770cd3; latest user message contains a differing revision string. No additional model weights or training.

## 2026-11-14T08:15:18.515429+00:00 — Qwen CPU inference preparation complete
- experiments/remote_a100/qwen-env-20261114T075906Z: isolated pinned Python 3.12 environment installed; dependency check, native config/tokenizer/processor CPU validation, all 13 model hashes and strict adapter/evaluator/collector tests passed. CUDA was not initialized and full model was not loaded.
- Guarded GPU smoke/development/full scripts and allocation/command documentation prepared. No live GPU validation, model metrics, other model downloads, training, job signals or holder changes. Correct verified revision retained despite task-text typo.

## 2026-11-14 — authorized pancancer interruption and recovery preparation
- Explicit user authorization supersedes earlier no-interruption rule. Current genuine workers are 38985 (GPU 1) and 39946 (GPU 3), both UNI2 seed20261024; remaining earlier jobs completed. Original controller 26041 and holder39703 identified; 202/210 outer jobs verified at preservation.
- Private process/env/config/report backups and scoped lifecycle scripts saved in experiments/remote_a100/holder_state/pancancer-20261114T083128Z-e6d4b1. Original training supports atomic periodic model/optimizer/epoch/history/Torch RNG checkpoints, not save-on-signal; unsaved progress will be reported rather than claiming exact mid-epoch resume.
- Recovery uses original source/controller logic with completed-task skipping and original GPU placement; source files unchanged. Independent ac_restore watchdog plus manual restore.sh prepared before shutdown. No signal sent yet at this entry.

## 2026-11-14T08:38:43.266430+00:00 — authorized interruption completed; Qwen grounding gate failed; training restored
- experiments/remote_a100/holder_state/pancancer-20261114T083128Z-e6d4b1: two active pancancer workers checkpointed at epoch30, private backups verified; all four GPUs released without lifecycle SIGKILL. Qwen loaded on A100, generated valid JSON, missed synthetic development target; full pilot not run.
- Genuine workers resumed with identical argv/cwd/environment and original GPU1/3 assignments; checkpoint history/signatures and later epochs verified. Original holder service restored under resumed original controller logic. No annotation changes, extra model weights, or training launched by AndroidControl. Detailed report: experiments/remote_a100/pancancer_restoration_report.md.

## 2026-11-14 — three-protocol Qwen grounding diagnostic prepared
- New run experiments/remote_a100/grounding-diagnostic-20261114T091006Z preserves original failed response, image, target, prompt, processor details and logs with hashes. Original evidence unchanged.
- Inspected image: prediction is on white background right of OPEN; no resize/crop in prior tensor grid. Official Qwen documentation describes native absolute processed-image coordinates; normalized A/B/C protocols remain explicit diagnostics, not retroactive reinterpretation.
- Existing development inventory is one synthetic screen/two instructions, only OPEN explicitly confirmed by user; requested additional independent development annotations. No final pilot groups used for tuning. Frozen A/B/C prompts, strict parsing/conversion tests and GPU0-only runner prepared. No pancancer/holder process modifications.

## 2026-11-14T09:16:25.377846+00:00 — Qwen A/B/C grounding diagnostic completed
- experiments/remote_a100/grounding-diagnostic-20261114T091006Z: six generations on one existing synthetic screen only; no final evaluation data used. A0/2 hits, B1/2 center hits with OPEN invalid, C0/2 valid outputs. These dependent fixtures are not a benchmark. Sixteen parsing/conversion tests passed; original miss reproduced, no resize/crop mismatch.
- Official sources support native absolute processed-image coordinates; proposed native point condition remains untested. No validated production protocol selected; independent reviewed development examples requested. GPU0 released; genuine job identities unchanged; no holder signals, new models or training. Report and scientific overlays saved.

## 2026-11-14T09:30:00.675248+00:00 — native absolute-pixel candidate prepared
- experiments/remote_a100/native-grounding-20261114T092631Z: preserved 50 prior diagnostic files with hashes; froze native point prompt/parser and inspected native processor. CPU checks passed for ten real nonpilot candidates, 20 synthetic landmarks and 11 invalid-output cases.
- No independent reviewed real-screen development set exists in current review inventory; separate ten-episode human-review import package prepared without targets or auto-approvals. All pilot episodes/duplicate clusters excluded; final labels not used.
- Native GPU evaluation and full pilot not run; empty predictions/null metrics explicitly recorded. Pancancer untouched, no CUDA initialization, holder changes, additional models or training.

## 2026-11-14T10:34:06.683296+00:00 — independent development review imported
- New Label Studio project 7, exactly ten source tasks with supplied unchanged XML. Served images and instruction strings verified; no annotations/predictions submitted.
- experiments/remote_a100/native-review-import-20261114T103500Z: private online database backup, task mapping, image/schema validation and review/export instructions. Existing Projects 1–6 content fingerprints unchanged. Awaiting human review; no inference.

## 2026-11-14T11:26:24.886555+00:00 — reviewed native grounding evaluation
- experiments/remote_a100/native-eval-20261114T112308Z: verified all ten Project 7 human approvals, identity/timestamps, rectangles and image/instruction hashes; original annotations unchanged.
- Frozen native-pixel v1 evaluated on GPU0: 0/10 hits, 0/10 valid coordinates. Raw outputs, latency/memory, independent scorer, overlays and report saved. Full pilot remains gated on reliability/manual inspection; no extra models/training, no Pancancer/holder signals.

## 2026-11-14T11:34:57.003139+00:00 — native output parser v2 audit
- experiments/remote_a100/native-parser-audit-20261114T113243Z: preserved original inference run; separately declared/tested single-json-fence adapter recovers 10/10 outputs. Grounding hits 7/10, using unchanged frozen human targets and processed-to-original transform. V1 remains untouched.
- No inference/GPU use, Label Studio changes, extra models or training. Annotator explanations confirmed evaluator-only via exact prompt reconstruction. Report, per-example comparisons and PNG/SVG overlays saved; full pilot remains gated.

## 2026-11-14 12:50 UTC — grounding misses adjudicated without inference
- **Completed:** Reviewed original screenshots and source records for all ten development examples; seven exact-box hits are genuine visible target hits. Task 58 has independent clickable-row and recorded-transition evidence; Task 61 selects a background icon above the intended foreground more icon; Task 62 shares a clickable row with Easy checkbox but label-tap effect remains unresolved.
- **Files:** experiments/remote_a100/grounding-adjudication-20261114T124723Z/grounding_adjudication_report.md and accompanying source extracts, verification scripts/logs, hashes and all_examples.json.
- **Validation:** All 192 previous-run files and 50 additional source files unchanged; ten original raw records/instructions/images and human annotation hashes verified. Frozen V2 result remains 10/10 valid, 7/10 hits; no boxes, responses, screenshots or historical metrics changed.
- **Decision:** V2 suitable as a frozen candidate for fresh independent development validation; sealed 19-group pilot remains on hold pending prospective criteria and control-region policy. No inference, downloads, training, GPU commands, app replay or Pancancer/process changes.

## 2026-11-14 14:30 UTC — grounding adjudication reproduced in new directory
- **Completed:** Rechecked all original screenshots and reproduced source-record checks from the prior adjudication; reviewed source records for all ten development examples; seven exact-box hits are genuine visible target hits. Task 58 has independent clickable-row and recorded-transition evidence; Task 61 selects a background icon above the intended foreground more icon; Task 62 shares a clickable row with Easy checkbox but label-tap effect remains unresolved.
- **Files:** experiments/remote_a100/grounding-adjudication-20261114T142847Z/grounding_adjudication_report.md and accompanying source extracts, verification scripts/logs, hashes and all_examples.json.
- **Validation:** All 192 previous-run files and 50 additional source files unchanged; ten original raw records/instructions/images and human annotation hashes verified. Frozen V2 result remains 10/10 valid, 7/10 hits; no boxes, responses, screenshots or historical metrics changed.
- **Decision:** V2 suitable as a frozen candidate for fresh independent development validation; sealed 19-group pilot remains on hold pending prospective criteria and control-region policy. No inference, downloads, training, GPU commands, app replay or Pancancer/process changes.

## 2026-11-14 14:46 UTC — source update prepared for GitHub
- **Completed:** Prepared annotation review/reconciliation code, reusable pilot and remote scripts, tests, and the latest grounding adjudication report for version control. Runtime data, private backups, model files, and original evaluation evidence remain local.
- **Validation:** 46 annotation/pilot tests and 8 mocked downloader tests pass with CUDA devices hidden; initial test-environment setup failures retained in /tmp/androidcontrol-precommit-*.log.
- **Publishing:** Target origin is https://github.com/Science520/AndroidControl.git. HTTPS Git authentication is unavailable and the connected GitHub app returns 404 for the repository; local commit can be created, remote publication requires repository access. No GPU or Pancancer changes.

## 2026-11-14 14:59 UTC — dedicated server GitHub authentication prepared
- **Changed:** Created a dedicated Ed25519 key outside the repository and configured repository-local core.sshCommand plus the SSH origin for Science520/AndroidControl. Existing server key and global SSH configuration unchanged.
- **Result:** Existing server identity hannshu authenticates to GitHub but cannot access the target repository. New public key must be registered by the repository owner before pushing; no private key is included in Git.

## 2026-11-14 15:08 UTC — GitHub upload completed
- **Completed:** Verified dedicated SSH repository access after the user registered the public key. Fetched main, confirmed no remote divergence, and pushed a01efff (validated code/adjudication update) and ee396b7 (server authentication setup) to Science520/AndroidControl main.
- **Preserved:** Uncommitted runtime evidence, model files, private backups, and all GPU/Pancancer processes remain untouched.

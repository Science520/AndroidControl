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

## 2026-11-14T15:19:30.033065+00:00 — prospective grounding review prepared
- **Completed:** Created Project 8 (tasks 68–87) for 20 source-verified candidates from 9 new episodes and 9 application packages, excluding all prior development/pilot episodes and their exact-image clusters. Visual-target and independently verified action regions are distinct; no boxes or predictions prefilled.
- **Files:** experiments/remote_a100/prospective-grounding-20261114T153500Z/ contains preregistered protocol, region JSON Schema, source-only previous-miss review, candidate/coverage manifests, read-only review validator/tests and Label Studio receipts.
- **Validation:** 15 contract tests pass; unsubmitted real export fails review gate. All 425 historical files, 78 source files and Projects 1–7 contents unchanged. Original 10/10 validity and 7/10 hits preserved.
- **Status:** Awaiting human submissions at http://127.0.0.1:8081/projects/8/data/. Only 20 candidates available toward target 25; 9 episode clusters, human contrast/functional coverage pending. No inference, downloads, training, GPU/Pancancer/holder changes or service restart.

## 2026-11-15T10:57:39.177685+00:00 — prospective form status fix
- **Changed:** Project 8 now allows visually_identified and not_testable together via independent checkboxes. New versioned schema/export adapter preserves legacy single-choice records and separates explicit visual identification from action testability.
- **Files:** experiments/remote_a100/prospective-form-fix-20261115/ contains amendment, configuration, validator, seven passing regression tests, backup and preservation receipts.
- **Preserved:** All tasks, annotations, drafts, predictions, other project records and original preparation artifacts unchanged. No inference, GPU/Pancancer changes or threshold changes; waiting for human review.

## 2026-11-15T13:39:19.474391+00:00 — post-annotation pipeline blocked by human QA
- **Completed:** Exported Project 8 in tmux and sealed checkpoint f6e92b47d4f6d27583402c847b103502e40c02010e928b6ef2442a0afffc4e19. 20 submitted tasks/21 annotations, 21 valid blue rectangles, exact images/instructions verified.
- **Gate:** All submissions select partial functional coverage without any verified action region/evidence; Task 68 has annotations 57/58 plus a draft. Task 76 search-bar versus search-icon wording flagged. No automatic corrections or approvals.
- **Files:** experiments/remote_a100/post-annotation-20261115/ contains six requested reports, field diagnostics, protocol hold manifest, private backup and immutable checkpoint.
- **State:** Development inference, sealed pilot, model comparison and training not run. Historical hashes and database content unchanged; no GPU/Pancancer/holder actions. Await human reconciliation, then a new checkpoint.

## 2026-11-15 16: reconciliation of Project8 visual-only annotations
- **What changed / was done:** Created versioned user-authorized reconciliation without altering any21 native submissions, draft106, task data or blue rectangles. Task68 selects58 explicitly; Task76 needs_context; all20 final functional_coverage values not_assessed. Added explanatory Project8 form headings only.
- **Files:** experiments/remote_a100/project8-reconciliation-20261115T161123Z/ (report, comparison, immutable checkpoint, adapter, tests, backup and preservation checks).
- **Result:**19 approved across9 episodes/9 apps,16 object/3 attribute; coverage passes,0 verified action regions.10 tests passed. Canonical checkpoint `2da30070ea505185c9c4c4434e039358a73f8b3b2893a9fa8f857af8624181e5`. Native Label Studio values remain historical; use canonical_development.json. No inference/training or GPU changes; explicit next-stage authorization required.

## 2026-11-17 — GUI factory inventory, adapters and bounded feature pilot
- **Changes:** Started experiments/gui_factory with immutable dataset acquisition receipts, source-preserving AndroidControl/AMEX/Uni-GUI adapters, episode/test exclusion guards, SQLite dependency queue and six persistent tmux worker classes. Only the verified artificial gpu_utilization_supplement process was stopped; no genuine research process was signaled or restarted. Four A100s visible, fifth unavailable; personal quota unverifiable, source downloads bounded.
- **Results:** 40 local AndroidControl episodes from one partial shard; all 33 nonreserved observations are official test, so no eligible local training data. Imported AMEX publisher sample and four Uni-GUI episodes (~16.2 MB source payload total). 41-step representation pilot produced 41 image/41 text/92 region/35 temporal vectors on one A100 with verified local Qwen weights. 11 adapter/queue tests pass.
- **Correction:** Teacher attempt1 failed after generation due to unary-minus precedence in entropy logging; failure log and exact code preserved. Fixed parentheses and added immediate generated-token/raw-text writes before diagnostics. No prompt/parser/threshold tuning. First failed batch's unpersisted outputs are unavailable; no fabricated recovery. Retry recorded separately.
- **Files:** experiments/gui_factory/scripts, datasets, registry, queue, runs, logs. Model inference remains separate from human annotation and sealed pilot evaluation. Student training gated by valid splits.

## 2026-11-17 — bounded GUI data-factory release completed
- **Artifacts:** experiments/gui_factory/README.md and all requested inventory, allocation, pipeline, representation, relation, annotation-queue and training-readiness reports; static artifact manifest and immutable release snapshot.
- **Observed:**41 sample steps/five episodes;41 image/41 instruction/92 region/35 temporal embeddings;8 valid machine teacher candidates (not verified hits);406 evidence-channel-separated relations;10 blind human-review tasks prepared, not imported into existing projects.19 contract tests and74 common-schema records validated.1,438 historical files and all prior Label Studio task/submission/draft/prediction rows unchanged.
- **Limits:** Four visible A100s, fifth unavailable; quota unknown,16.17 MB source payload acquired, no model download. Existing official train episodes are reserved, remaining local AndroidControl is test, so zero student updates and no pilot release. Source step gap preserved. Exact Weasel/gradient utility/ANN scaling and large training remain future gated work.
- **Persistence:** gui_factory, gui_embeddings, gui_teacher, gui_relations, gui_training, gui_evaluation tmux workers remain idle-ready; CPU monitor records utilization. No dummy GPU workloads restarted.

## 2026-11-17 — source-backed learning preparation and GPU leases
- **Changed:** Added versioned AITW acquisition and eligibility audits, Qwen3B PEFT LoRA training script, and resource_manager with private snapshots, idle-only locking, PID/start-time identities, child registration, independent watchdog and restoration verification. Busy preemption fails closed without a validated workload-specific checkpoint adapter.
- **Evidence:** Four idle A100s visible. Official Google Research README confirms CC BY4 dataset licensing; source generation/MD5/CRC verified. Corrected initial image import after official visualization code established raw RGB format; failed attempt log retained. Acquisition bounded at2GiB/750 complete episodes; no official-test data used for model input.
- **Status:** Data acquisition running in tmux. Training code prepared, no student update yet. Previous factory release, reserved annotations and model weights remain unchanged. PEFT0.15.2 installed into a separate dependency directory; original environments unchanged.

## 2026-11-17 — AITW source expansion and failed first split gate
- **Observed:** Acquired25 checksum-verified General shards,1,317,545,020 bytes,799 complete episodes;334 incomplete episodes excluded. Before perceptual filtering:632 train/72 validation episodes. Whole-episode duplicate quarantine leaves198 train steps/33 episodes and15 validation steps/2 episodes, failing the preregistered16-step/3-episode validation minimum.
- **Preserved:** Failed round under experiments/gui_factory/learning-20261117 with immutable failed_round_manifest.json; no student predictions or updates generated. All286 previous factory-release files and1,438 historical files still match hashes. Six lease and four action-schema tests pass; owner-crash watchdog recovery verified using only CPU children.
- **Next version:** learning-20261117-v2 extends ascending whole-shard acquisition to at most1500 complete episodes within the same2GiB cumulative payload budget, reusing verified source files. Duplicate and train/validation eligibility criteria are unchanged. Persistent queue runs validation then leased smoke/B1 only if gates pass.

## 2026-11-17 — second acquisition completed; training safeguards refined
- **Observed:** Second round reached the cumulative2GiB source budget at46 complete shards and2,146,460,533 bytes;1,154 complete source episodes/1,805 seen. Original verified shards/images reused through hard links; no second full download. Pixel-exact RGB-to-PNG verification and duplicate/split audit are running before training.
- **Code:** Version2 training runner records every screenshot exposure, processor grid, nonpadding/supervised tokens, requires finite nonzero gradients and asserts only LoRA parameters are trainable. Frozen code/input hashes are checked at each launch. Added separate dependency hash manifest and automatic report refresh on successful completion.
- **Lease correction:** Released/recovered leases now return their existing restoration receipt idempotently; explicit later verification writes a separate audit instead of overwriting a completed receipt. Six lease tests pass after this correction. No student updates yet.

## 2026-11-17 — first real Qwen LoRA baseline completed
- **Data:** Version2 passed the unchanged gate with478 training examples/53 episodes/12 activity packages and49 validation examples/5 episodes/3 packages. Complete AITW source acquisition:1,154 episodes across46 checksum-verified shards. Prior pilot/dev and33 AndroidControl test observations remain excluded.
- **Training:** Smoke2 updates completed. Its first restoration check failed; original failed telemetry was not retained by controller v1, but the independent watchdog verified idle recovery. Preserved exception logs and documented this limitation. Versioned controller v2 adds consecutive idle samples, immutable per-attempt receipts and serialized idempotent recovery; seven tests pass. Model/data/prompt/optimizer settings remained frozen.
- **B1 results:**64 optimizer updates,256 exposures/248 unique screenshots,102,723 nonpadding and8,070 supervised tokens; peak7.82GiB. Validation32 examples/five episodes:32 valid outputs,20 correct action types (62.5%), below68.75% majority-type comparator; conditional mean touch error0.4318 on19/22 gesture targets. Loss1.3209→0.5735. Single-seed validation only; no functional-success or algorithmic-improvement claim, no official-test or sealed-pilot evaluation.
- **Selection gate:** SciPy/HiGHS reference budget feasible; distinct instruction selection infeasible because456 screenshots each have only one distinct source instruction. Four solver tests pass. B2/B3 and relational controlled training deferred pending a verified overcomplete instruction pool; raw coordinate variation is not treated as complementary intent.
- **Annotation/resources:** Created Project9 with10 blind source-conflict tasks, zero annotations/predictions, no automatic training admission. Existing8 projects/87 tasks/77 annotations/1 draft/25 predictions unchanged. Remote service remains on8080 (user local forward8081), no restart. Both GPU runs have verified restoration; all four visible GPUs idle, no genuine original workload displaced. Persistent workers remain ready.
- **Files:** experiments/gui_factory/learning-20261117-v2/reports, runs, selection, annotation_queue, execution_amendment_01*; resource_manager/v2. Original factory release and failed data round retained.

## 2026-11-17 — original Pancancer restoration audit
- **What was done:** Audited private manifest without exposing environment values, original launchers/configuration/logs, checkpoint history, and live processes. Independently validated all 42 task completions, 210 model/result hashes, 1,260 inner histories, source hashes, and historical resume checkpoints.
- **Files:** experiments/gui_factory/reports/pancancer_current_state_and_restoration.md and pancancer_audit_20261117/{audit.py,audit.log,evidence.json}.
- **Result:** Both interrupted UNI2 tasks resumed on November 14 and completed normally (Surgen 12:16 UTC, MBC 14:03 UTC); controller summary completed at 14:03:59 UTC. No unfinished original workload remains. No process restarted/signaled, checkpoint overwritten, or GPU holder created. Four GPUs remain idle.

## 2026-11-17 — full-pass B1 budget registered after engineering run
- **Reason:** The sealed64-update run covered only256/478 examples (about0.54 passes). To fulfill a complete bounded baseline, registered a separate fresh-initialization three-pass run before its predictions:1,434 exposures,359 updates, final microbatch2. This is an explicit development-budget revision after the engineering result, not a claim that the expanded budget was preregistered before earlier outcomes.
- **Preserved/changed:** Same data split, source labels, prompt, processor, model revision, LoRA and optimizer hyperparameters; linear schedule spans359 updates, checkpoint/validation at120/240/359. No source/test/pilot change. Reuse identical frozen-base generation with source hashes; recompute initial loss. All prior metrics/checkpoints remain immutable.
- **Files:** experiments/gui_factory/learning-20261117-b1-full/ protocol, frozen inputs, train_bc.py, persistent queue job11 and controller-v2 lease. New common-schema AITW adapter exports527 already eligible records without modifying training inputs; separate immutable datasets/aitw_learning_v2 manifest.

## 2026-11-17 — partial GPU holder restoration inspection
- **What was done:** Inspected original private holder manifest/environment, actual source and parent/child lifecycle; checked B1 process, UUID allocation and terminal progress without changing any workload.
- **Result:** Original service is an all-GPU artificial matrix-multiplication load generator with no supported subset option; not restarted under user conditions. No approved scheduler interface available; GPUs1–3 remain idle pending reservation mechanism details. B1 naturally completed359 updates at09:08:44 UTC; launcher verified GPU restoration.
- **File:** experiments/gui_factory/reports/partial_gpu_holder_restoration.md. No holder copies, new training, signals or checkpoint/log edits.

## 2026-11-17 — three-pass B1 completed and sealed
- **Observed:**359 optimizer updates,1,434 exposures (each478 training example exactly3x),574,371 nonpadding and44,523 supervised tokens. Selected step359 by the frozen validation-loss rule; loss0.538890. Peak7.82GiB; training+final evaluation480.79s, excluding initialization and initial loss.32/32 valid outputs;17/32 correct action types (53.125%), below68.75% majority-type comparator. No functional/task-success or relational-superiority claim; no final-test or sealed-pilot use.
- **Verification:** All three full-run adapter/checkpoint hashes and optimizer/scheduler/Python/NumPy/Torch/CUDA RNG states verified. Exact three-exposure guard passed. Full-budget selection solver again finds no distinct instruction selection under exact quotas. GPU controller-v2 release verified consecutive idle samples; all four visible GPUs idle, no genuine original workload displaced.
- **Release:** experiments/gui_factory/learning-20261117-b1-full/artifact_manifest.json ID73b1cf27a3a5ae44d97234f62d533760ebf2880bf4a62a818074e90d8ab0e24f. Earlier engineering release IDc4674aabfc780693aba78412b54bc1ecd39da39aef27f37b884029d44821ed08 remains immutable. Common-schema source export527 records sealed separately. Project9 contains10 blind visual-only source-review tasks; existing records unchanged.
- **Deferred:** B2/B3/relational experiments require a verified overcomplete instruction pool; busy-workload preemption requires controller-specific adapters. Current workers/annotation service persist in tmux; no additional GPU job scheduled and no dummy workloads restarted.

## 2026-11-17 — historical GPU holder forensic investigation
- **What was done:** Compared November13 raw nvidia-smi/compute-app snapshots with November14 private process identities, archived source, ECHO October launch history and November17 stop receipt.
- **Result:** Confirmed39703 as the October24 ECHO artificial-load parent and35862 as its November14 replacement. Holder was suspended during the November13 high-utilization scientific training snapshot. One global parent/four children; no subset, UUID or reservation-only mode. Official reservation mechanism remains unidentified; PID namespace mapping is not proven.
- **File:** experiments/gui_factory/reports/historical_gpu_holder_forensic_report.md. No existing process or completed B1/Pancancer artifact changed.

## 2026-11-17 — exact original holder restored after B1
- **Result:** Original ECHO supervisor restored as PID4148, workers4150–4153 on GPUs0–3;545MiB and88% observed each. Original115-variable environment, argv, cwd, source hash and supervision verified; repeated restore produced no duplicate. No B1/Pancancer rerun or interruption. All65 frozen full-B1 artifacts unchanged.
- **Changes:** Added resource_manager/v3 with explicit suspension ledger, separate release/restoration states, idempotent recovery and independent retrying watchdog; default CLI wrappers route to v3, prior wrapper bytes archived. Nine safety tests pass. Idle queue workers migrated to versioned jobs_v3.py so declared GPU jobs require leases; same tmux session names restored after a recorded session-exit migration failure.
- **Report:** experiments/gui_factory/learning-20261117-b1-full/reports/original_gpu_holder_restoration.md. Historical reports, checkpoints and logs preserved; new policy supersedes no-holder-restoration for this exact user-authorized service.

## 2026-11-17 — retrospective B1 diagnosis and new relational authoring queue
- Verified frozen B1 artifacts; 32 saved predictions gave 39.89% balanced accuracy and 34.67% supported-class macro-F1. Generated per-class diagnostics and original-screen gallery without GPU use.
- Verified 46 AITW source shards; 275 objects remain cataloged. No new payload acquired without confirmed personal quota. All five existing eligible validation episodes already contributed to selection.
- Project 10 holds 100 train-only authoring tasks across 49 episodes and 12 apps. Exact-budget CPU solver again ruled out a distinct instruction selection in the current eligible pool; no training launched. Reports: experiments/gui_factory/relational-expansion-20261117/REPORT.md.

## 2026-11-17 — Git snapshot of current project
- **What changed / was done:** Prepared a local Git snapshot of current GUI factory code, experiment artifacts, training checkpoints and remote evaluation records, respecting existing ignore rules.
- **Why:** User requested committing the current project contents.
- **Validation:** Reviewed repository status, file sizes and common credential patterns. No code behavior changed or experiments rerun for this snapshot.

## 2026-11-27 — non-data source snapshot
- **What changed / was done:** Selected 110 new source scripts, tests, research documents and JSON/XML experiment configurations for a local Git commit; included this project record.
- **Files:** experiments/data_engine/, experiments/gui_factory/resource_manager/v4_multigpu/, PROJECT.md.
- **Why:** User requested committing the non-data project files.
- **Scope / validation:** Excluded raw datasets, annotations, predictions, checkpoints, generated figures, run artifacts, leases and modified runtime status/log files. Reviewed the explicit file list and scanned for common credential patterns; no experiment or training run launched. Existing tracked data and Git history remain unchanged.

## 2026-11-28 — non-data source and research documentation snapshot
- **What changed / was done:** Prepared a local Git commit of wrong-instruction evaluation scripts, GUIOdyssey acquisition/processing/training scripts, next-stage research documents and two research comparison tables (37 new files plus this record).
- **Files:** experiments/data_engine/research_reassessment_2027/, experiments/data_engine/second_dataset/gui_odyssey/{scripts,train}/, PROJECT.md.
- **Why:** User requested committing the current non-data project files.
- **Scope / validation:** Reviewed an explicit file list and scanned source/document files for common credential patterns. Excluded raw data, dataset manifests/splits, annotations, screenshots, checkpoints, predictions, generated outputs, downloaded tools, leases and runtime status/log changes. No code behavior changed or experiments rerun.

## 2026-11-28 — stage3 non-data project snapshot
- **What changed / was done:** Prepared a local Git commit of 22 new stage3 source scripts, research documents and proposed dose-response experiment configurations, plus this record.
- **Files:** experiments/data_engine/research_reassessment_2027/stage3/, PROJECT.md.
- **Why:** User requested committing current non-data project changes.
- **Scope / validation:** Reviewed the explicit file list and configuration structure; excluded datasets, checkpoints, generated results, run artifacts, leases and runtime status/log changes. No code behavior changed or training/evaluation launched.

## 2026-11-29 — stage3 updates and selective GPU manager source snapshot
- **What changed / was done:** Prepared a local Git snapshot of 38 new/modified non-data files: stage3 analysis and prompt-verification scripts, amended training/evaluation code, experiment configurations, research reports, and v5 selective GPU manager source/tests; included this record.
- **Files:** experiments/data_engine/research_reassessment_2027/stage3/, experiments/gui_factory/resource_manager/, PROJECT.md.
- **Why:** User requested committing the current non-data project files.
- **Scope / validation:** Reviewed the explicit file list and scanned common credential patterns. Excluded datasets, downloaded paper HTML, model weights, predictions/results, private allocation state, leases and runtime logs/status. Source changes were already present; no training, GPU operations or behavioral tests were run for this Git snapshot.

## 2026-11-29 — Stage 4 audit and counterfactual engine preparation
- **What changed / was done:** Read the five authoritative Stage 3 reports and all GUIOdyssey extraction, split, schema, training and evaluation scripts; added logged, CPU-only source/image audits, conservative counterfactual construction, independent validation, redundancy probes and research-design documents.
- **Files:** experiments/data_engine/research_reassessment_2027/stage4/.
- **Why:** Audit scientific validity and construct a provenance-preserving pilot before any further training.
- **Initial result:** Verified 4,102 eligible GUIOdyssey episodes / 62,079 records against raw eligible annotations; reproduced 114 validation typing steps (48 argument-in-goal, 66 absent), spanning 97 episodes. Found a precedence flaw in the historical training-data builder's sealed-episode assertion; historical scripts and data remain unchanged. Full image audit and pilot release are recorded in the subsequent completion entry.

## 2026-11-29 — Stage 4 audited pilot and research design completed
- **What changed / was done:** Completed all ten requested deliverables plus evaluation preregistration, reproducible CPU scripts, source/image/duplicate audits, masked human-review materials and an explicit internal-review hold decision.
- **Files:** experiments/data_engine/research_reassessment_2027/stage4/; counterfactual_manifest.json seals the release.
- **Results:** 800 episode groups, 11,966 total records, 600 train/200 validation groups. Audited 12,393 screenshots. GUIOdyssey has 11 exact train/validation RGB pairs and 485 near-matched validation-episode screens; excluded 420 connected train episodes. AndroidControl quarantine covers 27 episodes, including a source/image dimension mismatch at ac:2853:7. The selected pilot has zero exact/near cross-split image pairs, including cross-dataset checks. Eleven integrity/negative tests pass.
- **Evaluation / interpretation:** Reused 1,800 exact-prompt predictions from six existing checkpoints on 100 AndroidControl pilot episodes; these are retrospective, not new inference or confirmation. Two selected anchors are near original-checkpoint training screens. Independent history-type probes are weak, especially GUIOdyssey (63.9% versus 63.8% majority baseline). H4 remains unestablished.
- **Review / scope:** Prepared 24 masked tasks and 25 adjudication candidates locally, not uploaded; no verified near-miss semantic-conflict labels claimed. Training is held for decontamination, safe pipeline guards and independent sufficiency/semantic review. No sealed labels read, new model training/inference, model downloads, GPU leases, holder changes or Label Studio modifications.

## 2026-11-29 — stage4 non-data source and documentation snapshot
- **What changed / was done:** Prepared a local Git commit of 30 new stage4 scripts, research/report documents and human-review configurations, together with existing project-record updates and this entry.
- **Files:** experiments/data_engine/research_reassessment_2027/stage4/, PROJECT.md.
- **Why:** User requested committing current non-data project files.
- **Scope / validation:** Reviewed the explicit file list, configuration and common credential patterns. Excluded raw/generated datasets, review task payloads, private adjudication mappings, audit JSON outputs, release manifests, predictions, model weights and runtime logs/status. No code behavior changed or experiments launched for this snapshot.

## 2026-12-01 — download history inspection
- **What was done:** Inspected download/acquisition logs, shell history and recursive file modification times for November 29–30 UTC.
- **Findings:** November 29 stage4/logs/dependencies_uv.log records downloads starting for scikit-learn (8.7 MiB) and scipy (33.7 MiB); complete success and transferred bytes are not established. No November 30 last-modified files or explicit downloads were found. GUIOdyssey acquisition report dates the 86.3 GiB archive acquisition to November 27; saved stage3 paper HTML has November 28 modification times.
- **Limits:** Modification dates are not download audit records; shell history lacks timestamps. These checks cannot exclude unlogged, deleted or timestamp-preserving downloads. No datasets, code or running workloads changed.

## 2026-12-01 — independent Human–AI review preparation and project absence verified
- **Completed:** Verified Claude Code 2.1.325, authenticated session, noninteractive JSON/schema support and authenticated catalog entry claude-opus-5-5; no model generation. Prepared 24 randomized blind inputs with byte-identical screenshots, exact requested instruction, response schema and protocol in stage4/human_review/ai_blind_review/.
- **Gate:** Live Label Studio GET returned all 13 projects (IDs 1–13), no Stage 4 project and no additional page. Per user steering, reported absence; no project created or modified. Human completion, AI review, agreement and final adjudication remain pending; zero samples admitted by this review workflow.
- **Preservation:** All 75 historical Stage 4 artifact hashes verified before preparation. No human annotation decisions used, historical tasks/configuration changed, GPU operations, training or sealed-data access. Execution/export/comparison automation is not yet implemented; actual project and human-completion gate are required.

## 2026-12-01 — blind-review non-data source snapshot
- **What changed / was done:** Prepared a local Git commit of the blind-review preparation script, reviewer instruction, response schema and two review documents, including existing project-record updates and this entry (six files total).
- **Files:** experiments/data_engine/research_reassessment_2027/stage4/human_review/ai_blind_review/, PROJECT.md.
- **Why:** User requested committing current non-data project files.
- **Scope / validation:** Reviewed the explicit file list and scanned common credential patterns. Excluded screenshots, task payloads, generated manifests/model metadata/project-discovery records, datasets, model weights and runtime logs/status. No model calls, review execution, uploads or experiments were performed.

## 2026-12-01 — Stage 4 authorized upload preflight and title validation
- **Work:** Added a resumable, duplicate-guarded uploader in stage4/human_review/live_upload/upload.py using Python standard-library HTTP, JSON, SQLite and SHA-256 facilities. Verified all 75 sealed artifact hashes, all 24 original and serving-copy screenshot hashes, and all 24 authenticated HTTP image responses.
- **Result:** Label Studio 1.23.2 rejected the exact requested project title because its API limits titles to 50 characters. No project was created and no tasks imported. Requested a shorter-title choice; original full title can be preserved in the description.
- **Preservation:** Read-only database hashes confirm Projects 1–13 and all their project/task-linked records unchanged. No service restart, annotation writes, Claude calls, GPU inference or training.

## 2026-12-01 — Stage 4 Project 14 imported and complete inventory recorded
- **Completed:** Created exactly one new project, “Stage 4 · Context Sufficiency Review” (ID 14), through the existing persistent service; full intended title and reviewer protocol preserved in its description. Imported exactly 24 records from masked_tasks.json with the existing label_config.xml. Set maximum_annotations=1; no automatic prediction evaluation or preannotations. No service restart.
- **Validation:** All 75 sealed source artifact hashes intact. All 24 imported data records match source IDs/payloads; original/serving-copy/HTTP image SHA-256 matches verified, including after import. All 24 task APIs and authenticated HTML routes accessible; no graphical browser renderer available/tested. Zero annotations, drafts or predictions. Protected database row hashes for Projects 1–13 and all project/task-linked tables match the pre-creation snapshot.
- **Inventory:** Saved all 14 projects with task/submitted annotation/draft counts, last recorded activity, advisory classification and retention assessment in live_upload/project_inventory.json and .csv. Projects 2, 3 and 13 are retained synthetic/schema fixtures with annotations; archival candidates only, deletion safety unestablished, no archival/deletion performed. Project 13 is referenced in research provenance.
- **Files / result:** stage4/human_review/live_upload/{upload.py,inventory.py,creation_receipt.json,import_receipt.json,verification_report.json,project_inventory.json,project_inventory.csv,preservation_before.json,preservation_after.json} and logs. URL: http://127.0.0.1:8080/projects/14/data/ (server-local). Target-bearing files remain separate and were not imported. Claude review remains unstarted until all 24 human annotations are submitted; no inference, GPU work or training.

## 2026-12-01 — English Codex-assisted Stage 4 drafts for human checking
- **User steering:** User requested server Codex preannotation before their own inspection, then explicitly required English annotations. This supersedes the unassisted human-first flow for the exposed tasks; subsequent review of these drafts must be identified as AI-assisted, not independent human blind review.
- **Completed:** Visually inspected all 24 original masked screenshots with goals/history. Saved 24 English decisions locally in human_review/codex_assisted_review/decisions.json, with evidence, uncertainty and explicit AI provenance. Saved and API-read-back verified 23 English drafts for tasks 520–542 (draft IDs 180–202). Existing submitted annotation 124 on task 519 was detected by metadata, left untouched, and its AI suggestion retained only locally. No human answer content used to generate decisions.
- **Preservation / verification:** Existing Project 14 submission hash unchanged; no new submissions or approvals. Projects 1–13 linked records unchanged; all 75 sealed artifact hashes and 24 screenshot hashes verified. Added an English protocol update to Project 14 description/instructions. Original source payload and XML unchanged. No Claude execution, separate inference job, GPU work, training or service restart.
- **Access / files:** Server 8081 refused connection; persistent service accessed at http://127.0.0.1:8080/projects/14/data/. Draft results, local-only skipped suggestion, receipts, hashes, verification_report.json, save_drafts.py and progress log are in human_review/codex_assisted_review/. User must inspect/correct and submit each draft; the authenticated account owns the drafts.

## 2026-12-02 — human review frozen and English Opus 5.5 review launched
- **Human gate:** Verified exactly 24 source-matching Project 14 tasks with one non-cancelled submitted annotation each, reviewer ID 1 matching the configured account, ordered timestamps, no drafts, and original screenshot hashes. Exported complete human results separately with exclusive creation and read-only permissions to human_review/opus_review_20261202/human_review_frozen.json; SHA-256 fa4fcb88a34d3cdb6743951daf1d69d93113a0b07cd0572e55089e47a9f9a32d. All 75 original artifact hashes verified.
- **AI launch:** Authenticated catalog and CLI runtime confirm claude-opus-5-5. Fresh safe/restricted Claude Code session receives original PNG bytes, opaque ID, goal and previous actions only; no human results, Codex drafts, original targets or past discussion. Only StructuredOutput is enabled; no file/shell/web tools, MCP or session persistence. English output required. First response pending at this checkpoint.
- **Protocol / scripts:** Added freeze.py, run_ai.py, compare.py and preregistered ai_review_protocol.md. Native 4-vs-5 taxonomies retained; supported/not-clearly-supported coarsening declared before comparison. Existing sklearn/numpy selected for descriptive agreement and task bootstrap. Human review is AI-assisted (23 prior Codex drafts), not unassisted human reliability. No Label Studio writes, GPU work, training or service restart.

## 2026-12-02 — English Opus 5.5 review and human–AI comparison completed
- **Completed:** 24/24 English Claude Code records validated against the strict schema; runtime initialization and modelUsage verify claude-opus-5-5, no fallback. Raw and validated JSONL outputs, model metadata, hashes, protocol and logs sealed separately in stage4/human_review/opus_review_20261202/. Initial network attempts timed out because the isolated environment omitted proxy variables; those raw logs were retained, required proxy routing restored, and all successful reviews completed in fresh sessions with only StructuredOutput enabled.
- **Comparison:** Loaded human decisions only after the AI output seal. Preregistered supported/not-clearly-supported agreement is 17/24 (70.8%); Cohen kappa 0.2632, 10,000-task-bootstrap percentile 95% interval [0.0, 0.6], zero undefined draws. Native four-by-five confusion matrix retained. Secondary direct-pair agreement 15/20 evaluable human labels. These are descriptive Human–AI statistics, not human reliability or correctness; the human side was Codex-assisted and the two rubrics differ in strict uniqueness versus preferred action.
- **Disputes:** Seven coarsened label disputes (tasks 523,528,531,535,537,538,541); two additional action/evidence differences (532,540). Nine adjudication candidates preserve both original decisions, with final human decision/reason null and recovery-training eligibility false. Most label disputes share the same immediate action but differ in sufficiency scope. No decisions automatically overridden or samples admitted.
- **Preservation / files:** Projects 1–13 linked row hashes, all 24 Project 14 task and submitted annotation rows, 75 historical artifact hashes, and sealed human/AI export hashes reverified unchanged. No Label Studio writes or new project, no GPU work/training. Deliverables: human_review_frozen.json, ai_review_raw.jsonl, ai_review_validated.jsonl, ai_review_manifest.json, ai_model_metadata.json, human_ai_agreement_report.md, human_ai_confusion_matrix.csv, paired_review_comparison.csv, human_ai_adjudication.jsonl, review_preservation_report.md and final_delivery_manifest.json.

## 2026-12-02 — review workflow non-data source snapshot
- **What changed / was done:** Prepared a local Git commit of ten new review workflow scripts and protocol/report documents, together with existing project-record updates and this entry (eleven files total).
- **Files:** experiments/data_engine/research_reassessment_2027/stage4/human_review/{codex_assisted_review,live_upload,opus_review_20261202}/, PROJECT.md.
- **Why:** User requested committing current non-data project files.
- **Scope / validation:** Reviewed the explicit file list and scanned common credential patterns. Excluded annotation/review payloads, task inventories, statistics/comparison data, generated manifests/receipts, model metadata, raw outputs, screenshots, weights and runtime logs/status. No scripts executed, model calls, uploads or experiments performed for this snapshot.

## 2026-12-02 — stage5 non-data source and research snapshot
- **What changed / was done:** Prepared a local Git commit of two stage5 audit scripts and seven research/design documents, plus this project record (ten files total).
- **Files:** experiments/data_engine/research_reassessment_2027/stage5/, PROJECT.md.
- **Why:** User requested committing current non-data project files.
- **Scope / validation:** Reviewed the explicit file list and scanned common credential patterns. Excluded downloaded paper HTML, generated audit JSON, datasets, annotations, model weights, experiment outputs and runtime logs/status. No source behavior changed or scripts/experiments executed for this snapshot.

## [2026-12-12 09:49]
- **What changed / was done:** Stage 5 math audit, 5,895 CPU checks, counterbalanced role tests, masked ontology pilot, tree recovery, 600-episode evaluation freeze and v5 preflight. No training or GPU lease.
- **Files:** experiments/data_engine/research_reassessment_2027/stage5/{math_discovery,annotation,accessibility_tree,stage_a,stage_a_v2}, build_stage_a*.py, gpu_check.py, stage_a_execution_report.md, gpu_scaling_proposal.md and revised_acl2027_proposal.md.
- **Why:** Replace the human pilot with independent AI assessments and test whether provenance adds information beyond literal matching.
- **Result:** No incremental gain over goal membership on simple swaps. Verified 74,279 AX observations. Project 15 has 60 GPT predictions, no human annotations. A delayed API commit also created empty draft 16, preserved. Historical row hashes matched. Claude login expired. v5 refused mismatched GPU order. Direct shard refresh in progress.

## [2026-12-12 11:14]
- **What changed / was done:** Completed direct reacquisition and three-digest verification of all 20 official shards (49,930,232,975 bytes), reviewed named leads, rechecked annotation HTTP images, historical hashes, evaluation seal and v5 profile.
- **Files:** stage5/accessibility_tree/{finish_range.py,verified.json,acquisition_report.md}, math_discovery/{lead_followup.md,validate.py,unit_results.md}, annotation/verify.log and gpu_preflight.log.
- **Why:** Confirm acquisition integrity, preserve independent results and verify blockers.
- **Result:** 60/60 GPT predictions read back, Claude remains unauthenticated. GPU device order mismatch persists. No lease or training.

## [2026-12-12 12:07]
- **What changed / was done:** Prepared the Stage 5 research snapshot for Git, including source, reports, ontology, synthetic checks and reproducibility manifests.
- **Files:** PROJECT.md and experiments/data_engine/research_reassessment_2027/stage5/.
- **Why:** Publish the research work while keeping source data, model responses, evaluation examples, downloaded artifacts and runtime state local.

## [2026-12-13] Claude independent Stage 5 math review
- **What changed / was done:** Independent mathematical review by Claude (claude-opus-5-5): 23 full papers audited, Lemmas 1–2 (self-generated evidence; causal confusion from demonstrator histories), CPU analyses E1–E4, 20 exact counterexamples, 3,670 goal-only paired counterfactuals with automatic validators and an independent Claude audit of 100 items.
- **Files:** stage5/math_discovery/{CLAUDE_INDEPENDENT_MATH_REVIEW.md, paper_by_paper_assumption_audit.md, candidate_algorithms.md, counterexample_suite.jsonl, novelty_matrix.md, claude_vs_codex_disagreements.md} and stage5/math_discovery/claude_independent/.
- **Results:** 11.7% of typing targets unidentifiable from goal+history (E1); fabrications are not training replays (E2, refuted hypothesis); AX hard-precondition veto rejects 2.76% of demonstrated clicks and 5.08% of typing (E3); audit 80/100 valid, 22 validator–auditor disagreements preserved unresolved.
- **Preservation:** Codex's 5,895-row counterexample_suite.jsonl copied byte-identically (SHA-256 e16809…f617) to claude_independent/codex_counterexample_suite_20261212_preserved.jsonl before the requested path was written. Stages 3/4, Codex scripts and Stage A seal untouched. No training, inference, GPU use, Label Studio writes or GPT calls.

## [2026-12-15] Independent reassessment of GUI history and authorization

- Rechecked 60 checkpoint manifests across 15 adapters, 13 base files and archived predictions. Deleting history versus marking it empty changes accuracy by −9.98 points on first steps and +19.47 later. The paired interaction is 29.45 points [21.46, 37.56].
- [Report](experiments/data_engine/research_reassessment_2027/reassessment_20261215/REASSESSMENT.md) and [separate proposed pilot](experiments/data_engine/research_reassessment_2027/reassessment_20261215/NEXT_EXPERIMENT.md) cover 116 Gmail states and 27 recipient groups. Prefer Qwen3-VL-8B-Instruct for a conditional replication. CPU simulations only.
- Await approval and a matching v5 holder host. Both checks rejected the live UUID mapping. No leases, holder changes, inference, training, model or dataset downloads, sealed labels or Label Studio changes.

## [2026-12-18 12:49 UTC] AndroidControl v5 opened

- Isolated experiments/data_engine/research_reassessment_2027/history_acl_v5 at 9e2cf54. Preserved prior results and unrelated edits. Reproduced 145,260 archived outputs and all design CSVs, 10 paired schedules and 50 dose manifests. LOCK.md and data.json record the primary endpoint and fixed panel.
- Implemented Walsh assignment, paired LoRA training, exposure checks and independent GPU receipts. First reload stress trial passed, then 3,200 development exposures. Four registered cards and original alert service retained. Caps authorized for this cycle are 500k exposures, 500k requests and 120 GPU hours.
- Direct acquisition of the AndroidWorld configuration, 9B local validation, Gemma verification and UI-TARS download. Emulator has no KVM. Device outcomes and confirmatory results are pending.

## [2026-12-19 06:44 UTC] AndroidControl v5 primary study and draft

- [Report](experiments/data_engine/research_reassessment_2027/history_acl_v5/REPORT.md) and [seven-page draft](experiments/data_engine/research_reassessment_2027/history_acl_v5/paper/main.pdf). All 20 adapters passed. Replayed all 112,400 main outputs and verified the integer contrast. The paired change in same-action omission was +0.24 points with a 95% interval of [−2.00, +2.48] across ten training seeds on the reused 562-trajectory panel.
- The primary snapshot records 333,016 training exposures, 141,344 generations and 43.27 GPU hours including pilots. All 47 handoffs across 19 completed leases were verified. No zero readings on unassigned cards. Assigned cards showed transient zeros, including during model loading.
- Launched the authorized five-pair Qwen3.5-9B replication through the original controller. The detached continuation waits for clean exit and verified leases before further work. Gemma failed the capability gate. UI-TARS files verified. None of the three AndroidWorld restoration checks passed, so no policy episode was run. No Git submission or publication.

## 2026-12-19 14:15 UTC · AndroidControl scheduling and emulator status

- The first six 9B fits passed training exposure audits. The third wave is active. Verified 53 returns in 21 closed leases. Four-card scheduling is armed after this wave using the original per-card manager. The former producers have stopped at their boundary checks. The active jobs, receipts, training locks and witness are preserved. See [the scheduling amendment](experiments/data_engine/research_reassessment_2027/history_acl_v5/FOUR_GPU.md).
- Three AndroidWorld reset attempts timed out during system and launcher startup. No policy episode ran. One isolated recovery attempt is active, with unchanged scoring and image checks. [Status and recovery notes](experiments/data_engine/research_reassessment_2027/history_acl_v5_closedloop/README.md).

## 2026-12-20 02:19 UTC · AndroidWorld development and independent review

- The CPU pilot scored 16 of 16 episodes with one success. The 9B replication passed the gate and completed generation. The last offline wording block was running at this cutoff. The original manuscript is a primary-study snapshot.
- Started separate CPU-only preflights for the two 5102 templates while awaiting the registered GPU handoff. The prior waiting process exited before any 5102 policy decision. Two approved GPU targets, strict reset gates, the original holders and the budget checks remain in place. See [parallel pilot](experiments/data_engine/research_reassessment_2027/history_acl_v5_closedloop/README.md).
- Added an [English audit prompt](experiments/data_engine/research_reassessment_2027/history_acl_v5/CLAUDE_AUDIT_PROMPT.md) for an independent manuscript and evidence review. No external submission.

## 2026-12-20 03:25 UTC · Claude audit and prospective transfer study

- The previous offline controller finished all 84 verified handoffs. AndroidWorld 5102 completed 10 of 16 episodes at this checkpoint. GPU 3 did not pass all emulator reset checks. GPU 2 is processing the remaining episodes while all original holders stay registered.
- Recomputed the post hoc logit, occurrence and exact-object counts, donor comparison, pre-divergence LoRA product distances and the cancellation argument. Corrected panel grouping and fixed-prefix summaries in a separate namespace. The [Chinese audit](experiments/data_engine/research_reassessment_2027/history_acl_v6/REVIEW.md) and [merged English manuscript](experiments/data_engine/research_reassessment_2027/history_acl_v6/paper/main.pdf) supersede earlier snapshots for review.
- User increased the cumulative limits to 600,000 training exposures, 900,000 generations and 190 GPU hours. [Protocol](experiments/data_engine/research_reassessment_2027/history_acl_v6/LOCK.md) covers the event field, five three-arm checkpoint forks and 277 unscored GUIOdyssey episodes. All 55 task specifications passed a CPU dry run. Adapter and optimizer restore passed on CPU. The detached driver waits for clean AndroidWorld closure and the registered selective holder checks. See [live status instructions](experiments/data_engine/research_reassessment_2027/history_acl_v6/README.md). No new GPU result at this timestamp.

## 2026-12-20 03:41 UTC · Registered four-card handoff

- AndroidWorld 5102 closed, with 13 scored episodes, three successes and three null reset mismatches out of 16 planned. All four original holder contexts, supervisor identities and empty lease ledger passed the post-pilot audit. The [paper](experiments/data_engine/research_reassessment_2027/history_acl_v6/paper/main.pdf) was rebuilt with both pilots.
- A progress helper shadowed the prior telemetry import before any GPU lease. Archived the failed launch, renamed the helper to progress6.py, checked input hashes and restarted the detached client. All four event0-1 workers generated their initial batches under one registered lease. There were brief zero samples at startup. The 55 new handoffs and scientific endpoints are pending.

## 2026-12-20 · v6 completion and independent post-run checks

- The driver closed at 14:54 UTC with exit 0. All 55 handoffs were verified. A fresh check at 16:15 UTC found the original holder supervisor, one context per GPU and no outstanding leases. Total v6 charges were 90,000 exposures, 329,300 generations and 42.7363 GPU hours.
- Rechecked every decoded response and all training exposure traces offline. Independently reproduced the 12 primary tests and decisions. The field and panel findings replicated. Both type-only training arms recorded zero T omissions on the held-out conditions, but no training contrast passed the locked joint criteria. The event training suite failed its capability gate at seed 5102.
- [Post-run audit](experiments/data_engine/research_reassessment_2027/history_acl_v6/POSTRUN_AUDIT.md) includes the paired transitions, checkpoint drift and sensitivity to clustering. [Independent reviewer prompt](experiments/data_engine/research_reassessment_2027/history_acl_v6/CLAUDE_POSTRUN_PROMPT.md) is ready for external review. No external reviewer contacted.

## 2026-12-20 · AndroidControl v7 before generation

- Archived and verified 38 private review files. Recomputed the exploratory v6 H loss and prose reversal, kept 0/4 and rebuilt the [paper](experiments/data_engine/research_reassessment_2027/history_acl_v7/paper/main.pdf).
- [v7 protocol](experiments/data_engine/research_reassessment_2027/history_acl_v7/LOCK.md) covers two diagnostics, ten three-arm forks and a complete-log check. Updated prepare.py, worker4.py, controller client, parser, independent rescoring and paired analysis in the v7 directory. Authorized cumulative limits are 800,000 exposures, 900,000 decodes and 192 GPU hours. No new model outcomes at protocol freeze.

## 2026-12-20 · v7 inference batch amendment

- The first evaluation lease was interrupted through its registered owner for a projected timeout. Verified all four restorations. Preserved 576 complete rows and charged 192 possible in-flight requests. [Amendment](experiments/data_engine/research_reassessment_2027/history_acl_v7/AMENDMENT.md) records smaller decode batches, worker4.py slicing, controller settlement and both parsers' prefix checks. No scientific decisions or training changes.

## 2026-12-21 · v7 completed and audited

- The amended driver closed with exit 0. Independently rescored 195,782 replies, checked 210,000 exposures and verified 74 handoffs. Terminal checks found four original holders and zero leases. Total v7 compute was 32.5344 GPU hours.
- [Results](experiments/data_engine/research_reassessment_2027/history_acl_v7/REPORT.md) and [paper](experiments/data_engine/research_reassessment_2027/history_acl_v7/paper/main.pdf) report both criteria passed. Mixed training changed omissions by −3.39 pp and complete-history agreement by −0.26 pp. Added audit/check.py and exploratory cluster resampling in audit/sensitivity.py. No claim of general schema learning or online transfer.

## 2026-12-21 · v8 prospective coverage experiment

- Verified v7 type-conditioned errors and transitions. Strict probe exclusion left no unused local AndroidControl episodes. The owner approved using the earlier R panel, direct download of SmolVLM2, and stage-specific budgets in [v8](experiments/data_engine/research_reassessment_2027/history_acl_v8/AUTHORIZATION.md).
- Added renderers, training schedules, paired analysis, independent scoring, lease checks and detached reviews. The [lock](experiments/data_engine/research_reassessment_2027/history_acl_v8/LOCK8.md) reserves a separate development gate for D. No v8 generation yet.

## 2026-12-21 · v8 prospective C revision

- B started under f27c64c on R. With explicit owner approval after B started, sealed 285 in-domain Q episodes in e1d48c7 before C. Prior frozen feature computation is disclosed. C uses Q as primary and R for two secondary comparisons. D remains on R.
- [Amendment](experiments/data_engine/research_reassessment_2027/history_acl_v8/AMENDMENT8.md) includes a control informativeness rule, ratio intervals, app slice, phase boundary and unchanged ceilings. Tested batch identity and synthetic outcomes on CPU.

## 2026-12-21 · v8 diagnostics and C handoff

- Independently rescored 63,560 R replies and verified 30 holder receipts (5.5909 GPU hours). [Stage B](experiments/data_engine/research_reassessment_2027/history_acl_v8/STAGE_B.md) did not meet the joint diagnostic. Both arms had zero partial omissions. The closed grammar reduced agreement by 6.18 points relative to Mix.
- The original client stopped intentionally at the B boundary. The amended C queue started under 7a09c90 with validated holders. The separate non-Qwen gate was frozen at c190055. Direct model assets and the miniature CPU architecture check passed.

## 2026-12-22 · v8 closed and reconciled

- [Paper](experiments/data_engine/research_reassessment_2027/history_acl_v8/paper/main.pdf), [report](experiments/data_engine/research_reassessment_2027/history_acl_v8/FINAL8.md) and [claim changes](experiments/data_engine/research_reassessment_2027/history_acl_v8/CHANGES8.md). Reconciled 252,430 replies, 186,600 exposures, 14 paired contrasts and 82 verified holder handoffs.
- Both yielded 0/8,550 T omissions and 0/5,700 familiar surplus errors on Q. Sham halved omissions. Specific attribution and joint transfer remain unsupported. All three preservation tests passed. SmolVLM2 did not clear development after one calibration.
- The [technical amendment](experiments/data_engine/research_reassessment_2027/history_acl_v8/AMENDMENT8_RECOVERY.md) documents the departed standby. No output was repeated. The registered supervisor remained intact. A fresh three-sample check at 04:43 UTC on 22 December found all four cards at 88% with no leases.

## 2026-12-22 · v9 CPU baseline audit

- [Stage 0A](experiments/data_engine/research_reassessment_2027/history_acl_v9/STAGE0A.md) independently checked 132,990 replies and 240,000 existing exposure pairs. The audit's Q8 and Q9 table compares filtered outputs on both sides despite the raw Both column. Recomputed and retained both contrasts.
- The 37 R typing references were unreachable. Training exposure and bootstrap checks reproduced. The four registered holders were verified with no leases. No new GPU work or download.

## 2026-12-22 · v9 prospective study

- [Reconciled filter comparisons](experiments/data_engine/research_reassessment_2027/history_acl_v9/STAGE0A.md) and rebuilt the [corrected manuscript](experiments/data_engine/research_reassessment_2027/history_acl_v9/paper/main.pdf). No historical outcomes changed.
- [Model checks](experiments/data_engine/research_reassessment_2027/history_acl_v9/MODELS9.md) include direct asset verification for GLM and Gemma 4. [Q2](experiments/data_engine/research_reassessment_2027/history_acl_v9/PANEL_Q2.md) has 400 episodes. [First freeze](experiments/data_engine/research_reassessment_2027/history_acl_v9/protocol9.md) covers generations and Qwen training only. The secondary margin readout and other-family pilots remain separate.

## 2026-12-22 · v9 server launch

- Commit 01280b1 preceded new inference. The first 9,120 responses completed, with four restoration receipts, no unallocated zero samples and 0.151 to 1.120 seconds from each exit to observed active holder. The second four-device wave started at 16:49 UTC. Outcomes remain uninspected.
- [Family supplement](experiments/data_engine/research_reassessment_2027/history_acl_v9/family9/LOCK.md) uses a separate queue after the primary client closes. All four backend checks loaded the real model and propagated a gradient on a synthetic CPU batch. No family efficacy claim follows. [Monitor](experiments/data_engine/research_reassessment_2027/history_acl_v9/progress9.py) reports progress without reading model content into the terminal.

## [2026-12-23 15:54 UTC]
- **What changed / was done:** Prepared a five-minute Chinese talk on LoRA and shortcut learning, with paired mobile instructions as an illustrative application.
- **File(s):** [Presentation, script, citation worksheet and backups](论文分享_5分钟/).
- **Why:** Select two widely cited papers from the project literature for a short classroom presentation.
- **Result / effect:** Checked presentation structure, speaker notes, GIF frames, offline browser navigation and PDF layout. The OpenAlex snapshot covers 236 distinct matched records. No experiment or training files changed.

## [2026-12-23 16:27 UTC]
- **What changed / was done:** Wrote a Chinese literature review connecting low-rank adaptation, shortcut learning and instruction following in mobile GUI agents.
- **File(s):** [Word review](论文分享_5分钟/手机智能体如何学会按指令操作_中文综述.docx).
- **Why:** Extend the two-paper presentation with evidence on transfer and behavioral evaluation.
- **Result / effect:** Verified the single-column layout in LibreOffice Writer (10 pages including references), four tables and 23 distinct linked sources. The email example is illustrative.

## [2026-12-23 16:48 UTC]
- **What changed / was done:** Expanded the Chinese review of mobile GUI agents with comparative evidence on visual grounding, sequential decisions, language variation and end-to-end evaluation.
- **File(s):** [Revised Word review](论文分享_5分钟/手机智能体如何学会按指令操作_中文综述.docx).
- **Why:** Relate parameter-efficient adaptation and shortcut learning to the evidence needed for instruction following.
- **Result / effect:** Verified an 18-page single-column rendering in LibreOffice Writer, including three reference pages, seven illustrations, four tables and 46 linked publications and reports.

## [2026-12-24 03:27 UTC]
- Prepared the Chinese 算法续论 course report [Grover 搜索的停止策略与查询复杂度](算法综述/算法续论课程报告_Grover搜索的停止策略与查询复杂度.docx) using the supplied Fudan cover and both quantum computing lecture notes.
- Checked 10 body pages plus the cover and references in LibreOffice Writer. Verified 17 Word equations, 4 illustrations and 14 linked references. Recomputed all six rows of the query cost comparison by direct summation.

## [2026-12-30 10:10 UTC]
- Created [the Q400 BHE and grammar follow-up](experiments/data_engine/research_reassessment_2027/bhe_grammar_q400/) with an isolated input audit, inference worker, migrated-pod holder handoff, CPU fixtures and protocol. Run 20261230T100742Z-a21e.
- Verified 16 continuations, 400 screenshots and arrays, 2,000 prompts and the CPU replay. Protocol SHA-256 73840540d12032e6e382bedf4f9d15dfb32086d6e04cdab0b83168c79c9b1ce2 predates the technical runs. No historical outcome files changed.

## [2026-12-30 10:15 UTC]
- Sealed 256 technical smoke replies with a verified holder return. Implemented the read-only scoring wrapper, independent crossed and paired analyses, monitoring, timing audit, reproducible plotting and local documentation under bhe_grammar_q400.
- All four synthetic study designs passed, including Holm, sign symmetry and crossed resampling checks. Tested vector and raster output on a synthetic fixture. No pilot scoring.

## [2026-12-30 11:32 UTC]
- The 1,600-reply timing pilot passed. Both original holder identities and contexts were verified on return. Production continued across the chat interruption under the same frozen configuration. No resubmission.
- Added verify_run.py and its post.sh invocation in bhe_grammar_q400 to independently check all integer outcomes, the 40,000 crossed estimates, archived F batch position and width, and private permissions after sealing.

## [2026-12-30 12:58 UTC]
- Completed [BHE × grammar on Q400](experiments/data_engine/research_reassessment_2027/bhe_grammar_q400/results/20261230T100742Z-a21e/REPORT.md). Sealed and independently scored 64,000 replies in 16,000 complete four-way trials. All five holder returns verified. Total charge 5.3980 GPU-hours including pilots.
- The grammar attenuated BHE's advantage on both families. Residual differences under grammar were +0.5000 and −0.8125 points, both inconclusive after Holm correction. Verified every bootstrap estimate, compared archived free replies and compiled the local ACL draft, plot and table. No v9 or manuscript edits.

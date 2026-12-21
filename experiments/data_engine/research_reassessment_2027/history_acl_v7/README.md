# AndroidControl v7

Read [the corrected paper](paper/main.pdf), [changes](CHANGES.md) and [prospective protocol](LOCK.md). The revised paper uses v6 evidence until the final v7 pipeline succeeds. The v6 results remain frozen. Registered private files are required to regenerate the input cache, rescore and refit.

From this directory run `python -B progress7.py` for current jobs and individual restoration counts. Inspect private/driver.log, private/flow.log and private/driver.exit. Only a zero driver exit and the final report indicate completion of analysis. DONE in status.json refers to GPU cleanup. Use private/STOP_AFTER_PHASE to stop before admitting more work. Never delete that marker to force a restart.

Run `python -B audit_final_stats.py` here for the prior aggregate audit. It writes only into private/offline_audit. The optional --private mode needs prior local score files. explore.py regenerates the exploratory v6 tables. bash offline5.sh test_cpu.py checks the private caches and states. test_analysis.py exercises decisions in memory. No evaluation data go to external services.

On the registered node the driver checks manifest.json against the frozen commit and private inputs, schedules leases and checks exposure traces. The controller resumes each card on exit. Private telemetry samples can include zeros during loading and handoff. Rescore.py (lowercase filename) independently checks tokens and flags before analyze.py exports aggregated counts, contrasts, per-seed estimates, capability and batch checks. publish.py rebuilds the PDF. A failed job is never silently repeated.

The [technical amendment](AMENDMENT.md) records smaller inference batches, a prefix-only recovery and conservative charges. See continuation.json for the amended hashes. The original launch, budget entries, restoration evidence and 576 retained replies remain in private storage.

## Completed 2026-12-21 UTC

[Results and limits](REPORT.md) · [primary counts](counts.csv) · [paired effects](contrasts.csv) · [seeds](seeds.csv) · [capability](capability.csv) · [restoration](restoration.json).

The driver exited 0. Its generated summary is FINAL.md and the original generated TeX fragment is paper/vseven.tex. The final manuscript uses paper/mixed.tex and paper/checks.tex for the edited presentation. Run bash paper/build.sh to compile. Recheck public results with python -B audit/check.py. The --private option also verifies the continuation hashes, local evidence, budget and review backup. The separate exploratory analysis in audit/sensitivity.py needs local paired scores. Do not restart the completed queue.

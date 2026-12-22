# Family preflight and controls

Run the aggregate monitor from the v9 directory with `python -B progress9.py`. A running holder protects every card without a lease. The family client waits for the complete main queue including the final audit. Its waiting state is recorded in private/family/queue.log.

The isolated Gemma overlay fixes the unregistered model configuration. Loading either larger model requires the existing environment's libstdc++ when the PEFT import also loads pyarrow. The CPU check and the controller worker both select that library. Both models loaded all weights without missing, unexpected or mismatched tensors. We attached 80 GLM and 66 Gemma decoder projections. The full GPU memory and performance checks remain conditional on the pilots. CPU tests use synthetic inputs. The Gemma processor requires a nested list for batches with several images and texts.

The GLM training terminator is 151336, the user boundary. Gemma uses 106, UI-TARS uses 151645 and Smol uses 49279. Native generation stop sets are retained. The synthetic batches use image dimensions 360 by 720 and 384 by 768. Visual token counts vary by input and processor.

The monitor reads counts without showing replies. Public family tables contain only aggregate outcomes. No application performance is inferred from the CPU checks.

All four native models passed the synthetic CPU backward check with a nonzero adapter gradient on December 22. This includes the corrected nested-image Gemma batch. The complete GLM and Gemma files were verified before these checks. The family tests also check all six schedules and 1,600 synthetic self-agreement cases through the inverse coordinate map.

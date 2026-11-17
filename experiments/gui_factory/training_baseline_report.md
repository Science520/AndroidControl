# Baseline training readiness

Observed:0 eligible official-training records and0 validation records in the nonreserved local pool. The35 local AndroidControl training episodes are already reserved for pilot/development; the33 remaining observations are official test. The41 acquired sample steps have unspecified source splits and remain unassigned. No relabeling or test training occurred.

Completed a bounded baseline configuration/readiness artifact, not a trained model. runs/training_readiness_v1/baseline_config.json records action-type/optional point head objectives, fixed per-seed initialization, seeds13/37/73, AdamW schedule,100-update initial cap, batch8, required checkpoint state and validation/throughput logs. A runnable large trainer, LoRA/QLoRA tuning and trained checkpoints are not part of this release. No gradient/marginal-utility comparison ran.

Next dependency: acquire fresh official AndroidControl or CMGUI training episodes plus a separate validation pool, or prospectively register duplicate-component/episode-safe splits for a sufficiently expanded unassigned corpus. Do not decide split assignments from favorable teacher predictions. First measure a small frozen-feature head baseline; only then budget VLM fine-tuning. The19-group sealed pilot remains untouched and is not a training dataset.


# Pancancer interruption, Qwen smoke test and verified restoration

Run `pancancer-20261114T083128Z-e6d4b1`. Explicit user authorization superseded the previous no-interruption rule. At inspection only two genuine pancancer workers remained: earlier tasks on GPUs 0 and 2 had already completed. We preserved 202 verified outer-fold results and did not recreate completed training. All four GPUs were temporarily released, verified by an empty compute-process query and gpu_released.json.

## Preservation and shutdown

Original controller PID 26041; workers 38985 (SURGEN UNI2 seed20261024 GPU1) and 39946 (MBC UNI2 seed20261024 GPU3). Original holder parent39703 and its worker identities were separately recorded. Full original argv, cwd, executable, private environment, source/configuration copies, report snapshots, logs and checkpoint copies are under owner-only private/. No secrets are reproduced here.

Supervisor was SIGSTOP-paused to prevent replacement launches, then only the two verified workers were SIGSTOP-frozen while copying existing atomically saved checkpoints. Checkpoint copies were SHA256-verified and CPU-loaded to verify model, optimizer, epoch/history, fit signature and Torch CPU/CUDA RNG state. Workers received SIGTERM then SIGCONT to deliver it; after exit, the supervisor received SIGTERM/SIGCONT and ran its original cleanup. The original holder then received SIGTERM and exited. No SIGKILL was issued by this lifecycle. Complete timestamped signal history is logs/lifecycle.jsonl.

There is no checkpoint-on-signal API in these workers. Existing checkpoints are saved at epoch1, every five epochs and configured evaluation points. Both preserved current fits were at epoch30; up to four completed unsaved epochs plus an in-progress epoch could be recomputed. No scheduler exists in this training loop; Python/NumPy RNG state is not persisted. Exact interruption-point resumption is NOT claimed. The native loader restores checkpoint model/AdamW/Torch RNG and saved progress. Every checkpoint version copied before interruption remains preserved, even when native training subsequently replaces its working checkpoint.

- `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/pancancer_decoder/runtime/experiments/tea_graph_survival_v1/surgen/UNI2/fits/UNI2_seed20261024_fold2/lr0.0001_inner0.pt`; backup `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/holder_state/pancancer-20261114T083128Z-e6d4b1/private/checkpoints/surgen/UNI2/UNI2_seed20261024_fold2/lr0.0001_inner0.pt`; epoch 30; SHA256 `d52a00ad2736cc3f74958b802b656c65bb14dafeb14e16f3ebd6e18450ebddcb`.
- `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/pancancer_decoder/runtime/experiments/tea_graph_survival_v1/mbc/UNI2/fits/UNI2_seed20261024_fold0/lr0.0003_inner1.pt`; backup `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/holder_state/pancancer-20261114T083128Z-e6d4b1/private/checkpoints/mbc/UNI2/UNI2_seed20261024_fold0/lr0.0003_inner1.pt`; epoch 30; SHA256 `bafc13ff46a1bf2888d2f222d8d05f2e697a5a3824f0eeb942ad3ed8ad36595c`.

## AndroidControl measured result

Canonical checkpoint 6d37189251d73eaa51bd217f6f803b0a7525dfc0a2f108c7bddae7fa9dda36bb remains unchanged: 19 approved groups, 76 instructions, 15 episodes; Task2 rejected. Model revision 66285546d2b821cf421d4f5eb2576359d3770cd3. GPU0 NVIDIA A100-SXM4-80GB; BF16, native Qwen processor/model, SDPA, greedy decoding.

- Model loading: **passed**, 8.844s.
- One development generation: **executed**, 4.988s generation / 5.073s preprocessing+generation.
- Peak allocated CUDA memory: 8,131,575,808 bytes (7.573 GiB). Peak reserved: 8,248,098,816 bytes.
- Strict JSON/normalized-coordinate parsing: **passed**.
- Development target grounding: **FAILED**. Raw response `{"state":"click","x":0.49875,"y":0.326388}` maps to (279.300, 274.166) pixels. OPEN target [30,150,250,300] excludes that point. Target annotations and coordinate units were not changed or clamped.
- Development evaluation beyond first smoke: **not run**. Full 19-group pilot evaluation: **not run**. No pilot performance metrics, training or additional model downloads.

The smoke receipt's legacy `status: passed` means click parsing passed; `development_grounding_passed: false` and nonzero process exit establish overall smoke failure. This reporting ambiguity is explicitly corrected here without rewriting the failed-run evidence. No claim of overall smoke success is made. Saved predictions, tensor shapes, prompt/config/adapter hashes and logs are under smoke/ and logs/smoke.log.

The observed point is outside the intended development control. This is a measured grounding miss, not proof of a language-understanding failure. CPU coordinate-conversion tests had passed; no supported coordinate-unit reinterpretation was found. The gate was honored and restoration started immediately.

## Verified genuine training restoration

| Original PID | Resumed PID | GPU | Checkpoint epoch → observed epoch | Original log |
|---|---|---|---|---|
| 38985 | 36028 | 1 | 30 → 40 | /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/pancancer_decoder/logs/tea_graph_survival_v1/train_surgen_UNI2_20261024.log |
| 39946 | 36029 | 3 | 30 → 40 | /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/pancancer_decoder/logs/tea_graph_survival_v1/train_mbc_UNI2_20261024.log |

Original worker argv, entire environment and working directory match exactly. Post-resume checkpoints have matching fit signatures and identical saved history prefixes, plus newly completed epochs/optimizer state; this verifies actual training progress rather than memory occupation. Original supervisor logic runs as PID 35890 via resume_controller.py: original controller/worker/training sources remain unchanged; the shim skips hash-verified completed tasks and preserves the two unfinished tasks' original GPU assignments. Its original locks, signal cleanup, worker management and holder lifecycle remain active. No four-worker restart is claimed because only two workloads were unfinished.

Original holder service relaunched using original argv/environment/cwd as PID 35862. The resumed genuine controller then suspended its exact new worker identities, matching the original operational relationship. This is the original service, not a dummy replacement. Its original automatic restoration runs when the genuine controller exits. No duplicate holder/controller was launched; the independent watchdog's second restoration call detected the live controller and returned.

All AndroidControl model processes exited before restoration. Final GPU state:

```text
index, uuid, memory.used [MiB], utilization.gpu [%]
0, GPU-85ad0f3d-6017-50ba-720c-e4016c54ae3b, 0 MiB, 0 %
1, GPU-2c2a579c-59d7-a2aa-0578-6f9130148c02, 23529 MiB, 93 %
2, GPU-f88cf351-0ffe-8914-8f5b-657c2f162c8c, 0 MiB, 0 %
3, GPU-ba0fee6a-6a1f-6333-652f-c0c2b63e274d, 48073 MiB, 92 %
```

## Persistence and recovery

Main execution ran in ac_eval. Independent ac_restore watchdog was armed before shutdown and verified idempotent recovery; it does not depend on shell EXIT traps. restore.lock serializes restorations, and PID/start-time checks prevent targeting reused PIDs. state.json now records restoration_verified/recovery_required=false, so a manual recovery invocation is a no-op for this completed lifecycle.

Manual recovery command (only needed for an unfinished lifecycle): `bash /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/holder_state/pancancer-20261114T083128Z-e6d4b1/restore.sh`. Attach: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux attach -t ac_restore`. Read logs/run.log, logs/watch.log and logs/restored_controller.log. Scripts and private manifests must remain available while resumed training runs because the recovery supervisor imports original code through resume_controller.py.

Remaining experiment issue: synthetic development grounding gate failed; Qwen full evaluation remains outstanding. Pancancer restoration is verified successful from saved checkpoints with the stated unsaved-progress limitation.

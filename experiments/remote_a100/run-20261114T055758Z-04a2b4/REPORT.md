# Qwen 3B evaluation prerequisite report

Run run-20261114T055758Z-04a2b4, observed 2026-11-14T05:59:08.903251+00:00.

Evaluation stopped before loading: every A100 is assigned to a genuine pancancer training worker. GPU identities/utilization and PID ownership are in gpu_inventory.json and gpu_processes.json. No job or holder was signaled, interrupted, resumed or restarted. The existing controller owns holder suspension/restoration. Free VRAM is not an idle allocation. A free dedicated A100 allocation is required to proceed under the user's instruction.

Canonical checkpoint: 6d37189251d73eaa51bd217f6f803b0a7525dfc0a2f108c7bddae7fa9dda36bb. Latest checkpoint confirmed. Official collector revalidated source/review revision bindings and structural eligibility; its compact groups exactly match the existing sealed dataset. 19 approved groups, 76 instructions, 15 episodes; 19 screenshot hashes verified. Rejected Task 2 excluded. No annotation or canonical dataset was modified; collector revision bookkeeping was redirected to this run only.

All 13 Qwen files rehashed against the pinned manifest and upstream LFS SHA256/Git blob hashes. Revision 66285546d2b821cf421d4f5eb2576359d3770cd3. Verification details: model_verification.json. Separate inference environment not yet created or validated; installed package inventory recorded without initializing CUDA. No other model downloaded.

Model loading: NOT RUN. Development smoke test: NOT RUN. Coordinate grounding: NOT RUN. Full evaluation: NOT RUN. No predictions, measured metrics, latency or memory benchmark exist; corresponding result CSVs/metrics are deliberately absent. No training launched. No prompt/adapter was frozen because development validation has not run.

## Resume condition

Provide an idle allocated A100, or allow the existing genuine controller to finish naturally and then recheck allocation and holder ownership. Do not terminate those workloads. After allocation: create an isolated inference environment, validate native Qwen processor/model and strict normalized JSON adapter on development-only examples, then freeze configuration and evaluate the existing approved dataset.

## Logs

`/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux attach -t ac_eval`

`tail -n 80 /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/run-20261114T055758Z-04a2b4/logs/preflight.log`

`cat /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/run-20261114T055758Z-04a2b4/preflight.exit`

# Prepared commands — GPU steps NOT EXECUTED

All paths below are relative to the AndroidControl repository unless absolute. No additional model weights are fetched. Set a real allocation JSON path only after obtaining an exclusive A100 as described in gpu_allocation_instructions.md.

```bash
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
RUN="$PWD/experiments/remote_a100/qwen-env-20261114T075906Z"
TMUX_BIN=/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux
# Inspect completed CPU gates first:
cat "$RUN/install.exit" "$RUN/cpu_validation.exit"
# Run sequentially inside ac_eval; replace paths with actual evidence:
"$TMUX_BIN" new-window -t ac_eval -n qwen_smoke "bash '$RUN/run_gpu.sh' smoke '$RUN/allocation.json'"
# Only after smoke exits 0 and raw response/grounding checks pass:
"$TMUX_BIN" new-window -t ac_eval -n qwen_development "bash '$RUN/run_gpu.sh' development '$RUN/allocation.json'"
# Only after development exits 0; supply its exact receipt:
"$TMUX_BIN" new-window -t ac_eval -n qwen_full "bash '$RUN/run_gpu.sh' full '$RUN/allocation.json' '$RUN/executions/ACTUAL-DEVELOPMENT-RUN/result/qwen3b_smoke_test.json'"
"$TMUX_BIN" attach -t ac_eval
```

Each launcher makes a unique executions/TIMESTAMP-MODE-PID directory with execution.log, PID, exit status and final GPU snapshot. Tail that exact execution.log. A failed run is retained; do not overwrite/reuse its result directory.

Smoke uses one synthetic development UI instruction. Development uses two separate calls (OPEN and SAVE) on the synthetic UI. Those images/instructions are unrelated to the approved canonical episodes. Developer target boxes are loaded only after generation to check pixel grounding; they never enter the prompt. Both must parse and ground correctly before full evaluation. CPU preprocessing additionally checks one original screenshot without generating predictions.

Full evaluation uses the existing sealed canonical dataset: checkpoint 6d37189251d73eaa51bd217f6f803b0a7525dfc0a2f108c7bddae7fa9dda36bb; 19 approved groups, 76 independent calls, 15 episode clusters. Task 2 remains excluded. Every call receives only screenshot and current instruction. Bookkeeping IDs and evaluator targets do not enter the model. The adapter and prompt/config/dependency/evaluator hashes must match the development receipt.

The existing evaluator remains unchanged. Pair joint accuracy means all four variants correct. Intent switch accuracy averages A/B joint correctness for the two paraphrase slots. Paraphrase consistency is correctness-aware paired accuracy, not exact location agreement. Legacy invalid_action_rate counts all non-clicks, including abstentions; the runner additionally reports malformed_action_rate and abstention_rate separately. Existing episode-level bootstrap covers the five legacy metrics; abstention/malformed rates are descriptive only. Error categories are observational flags, not proof of language-understanding failure.

BF16, native Qwen2_5_VLForConditionalGeneration, native Qwen2_5_VLProcessor, SDPA, greedy decoding, max_new_tokens=128, processor min_pixels=256*28*28 and max_pixels=1280*28*28. Normalized coordinates map to original image x*width/y*height; coordinates are never clamped. Unit 1.0 is valid JSON output but falls outside half-open image targets. No FlashAttention extension required.

GPU execution remains untested. If loading, preprocessing, parsing or grounding fails, preserve the run and diagnose before proceeding. No training or additional model downloads are authorized by these commands.

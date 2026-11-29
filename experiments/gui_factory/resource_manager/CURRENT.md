# Current resource policy

Use the five default CLI wrappers, which now dispatch to **v3**. See [v3/README.md](v3/README.md). The older README and v1/v2 controllers describe historical policy and must not govern new experiments. Exact original holder restoration is now mandatory for every holder suspended by a new lease. No existing B1 or Pancancer experiment is to be restarted by this change.

## Addition, 2026-11-28: v5 selective per-GPU leases

`v5_selective/selective.py` lends individual GPUs from the running ECHO holder by stopping and continuing that GPU's own worker (SIGSTOP/SIGCONT); the holder is never stopped or relaunched and GPUs that are not allocated are never signalled. It was added at the user's instruction of 28 November 2026 and validated synthetically and live (`v5_selective/README.md`). v3 and the v4 adapter are unchanged and still suspend the whole four-GPU service; the five default CLI wrappers still dispatch to v3. A v5 lease holds the factory GPU lock, so a v3 lease cannot run at the same time.

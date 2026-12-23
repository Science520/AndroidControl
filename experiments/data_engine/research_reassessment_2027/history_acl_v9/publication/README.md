# Archiving the v9 replication study

The publisher reads the family controller's files. It cannot start a training run or extend a lease. Run it from a Python environment with the dependencies of analysis9.py, an offline Tectonic cache and noninteractive Git push access. It requires the initial local main tip to match origin/main. The process holds a single-instance lock and can resume from private/publication/state.json.

```sh
python -B publication/test_publish.py --build
python -Bu publication/publish.py >>private/publication.log 2>&1
```

The watcher checks every 45 seconds until the final report is pushed, the queue exits with an error and verified batches have been saved, or the December 31 UTC cutoff arrives. A transient push failure leaves a local commit for retry. It never force-pushes. A fast-forward outside v9 can be adopted after both the local tracking ref and the live remote match HEAD. Unpublished commits, changed v9 files and divergent branches still require reconciliation. A dirty paper tree prevents automatic replacement of the manuscript.

## Reading the archive

Each file under batches covers one verified four-job wave. The codes g, e and t denote GLM-4.1V-9B, Gemma 4 E4B and UI-TARS-1.5-7B. The number is the zero-based first job in a 36-job grid. Parent rows have zero predictions. The other arms are H (Full), T (Deletion), I (Insertion), Z (Both) and S (Sham). Each continuation supplies eight rows of 400 replies. Fields follow family9/score_family.py. The tables contain counts only. The batch files overlap the final count files and must never be added to them.

An incomplete grid is a progress record only. A model enters the paper after all nine waves, a match between its 240 final cells and the archived counts, and independent recomputation of its decision from the count table. The final results commit is pushed before compiling the appendix. Both successful and unsuccessful replications are reported. The pilot decisions and the final family ledger record exclusions separately. No weights, screenshots, prompts, generated text or per-screen outputs are published.

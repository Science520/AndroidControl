# Reproducibility record · 15 December 2026

The checkout baseline was `cf0f8ec1aecdb72f4c39f38144e4c039fc1df77d` on main. All paths in the data inventories are relative to AndroidControl. Work products remain in this dated directory except for an appended project tracker entry. All digests use SHA-256.

|Inventory|What was checked|
|---|---|
|[input_hashes.json](input_hashes.json)|5,882 file paths including prior reports and scripts, v2/A source, training manifests and exposures, intermediate and final checkpoint files, Stage A seal and cases, counterfactual and review records, validation predictions and PNGs. A source digest records file identity without implying all rows were evaluated.|
|[base_hashes.json](base_hashes.json)|Encoder registry plus all 13 listed local base files, freshly compared to the registry by [verify_base.py](verify_base.py).|
|[history_inputs.json](history_inputs.json)|Exact validation inputs for the history contrasts. [history.py](history.py) computes the factorial analysis and [marker.py](marker.py) isolates the difference between two missing-history formats.|
|[ax_hashes.json](ax_hashes.json), [ax_gmail.json](ax_gmail.json), [extra_inputs.json](extra_inputs.json)|Tree indices and compressed streams, schema files, additional source files and holder profile digest. [screen.py](screen.py) and [gmail.py](gmail.py) join only the selected train cases.|
|[frozen.json](frozen.json), [RUN_INPUTS.sha256](RUN_INPUTS.sha256)|Pilot prompts, local labels, relevant model files and source identities, then the operational scripts and job specification. Separate from the historical Stage A seal.|
|[paper_hashes.json](paper_hashes.json)|Cited papers retrieved directly in this review, URLs, digest of actual PDF bytes and extracted text. Temporary downloads were held under `/tmp/reassess20261215`. No models or datasets were acquired.|
|[web_hashes.json](web_hashes.json), [metadata_hashes.json](metadata_hashes.json)|UTF-8 digests of returned browser text for web-only sources including the two ACL PDFs, model metadata and project pages. Grouped entries hash the JSON-serialized tool text. Metadata tuples give URL, returned string length and digest. These describe the tool representation, which can include dynamic text, partial content or retrieval errors. They cannot verify publisher PDF bytes or model weights. Confirm revisions again when acquiring.|
|[SHA256SUMS](SHA256SUMS)|Dated folder files as of delivery, excluding the digest list itself and future outputs. Verify with `sha256sum -c SHA256SUMS` inside this directory.|

The initial search scripts `sources.py`, `extra.py` and `background.py` and their logs record exploratory retrievals, including unrelated hits and network timeouts. Their raw inventories are not a bibliography. Use the cited links in [the matrix](LITERATURE.md) and [evidence audit](EVIDENCE.md). Model hosting and ACL metadata were checked via browser when direct retrieval failed.

Successful CPU evidence is in [audit2.log](audit2.log), [history2.log](history2.log), [marker2.log](marker2.log), [screen2.log](screen2.log), [gmail.log](gmail.log), [tests.log](tests.log) and [sensitivity3.log](sensitivity3.log). Earlier attempts are retained. The first audit included probe prompts, the first preflight had a path error, and the first subgroup check assumed raw address counts survived lowercasing. The current preflight [preflight2.log](preflight2.log) failed on a genuine UUID mismatch. The synthetic oracle and shortcut outputs test code only. No model output directory was created.

The prepared prompts, local keys, cases, logs and job paths may contain sensitive data. Keep them and all future predictions private. This folder restricts access and ignores raw derived material in Git. A public replication package would require redaction, licensing checks and an independent regeneration recipe. Do not run exploratory acquisition or audit scripts over the evidence directory when verifying this record. Use the checksums and the read-only preparation checks in [the runbook](NEXT_EXPERIMENT.md).

Final validation used the [CPU self-tests](final_cpu.log) and a second [read-only preflight](preflight_final.log) at 09:09 UTC. The ledger remained empty and the UUID mismatch persisted. The launch blocks passed Bash syntax checking. No GPU worker was tested.

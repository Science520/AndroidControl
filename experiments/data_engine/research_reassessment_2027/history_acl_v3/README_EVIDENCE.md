# Evidence for the history-key study

Local research copy. This folder contains the anonymous review draft, aggregate analysis results, source tables and code to validate aggregate counts and render figures. No raw episodes, screenshots, raw user text, checkpoint weights, per-instance token IDs or hardware identities are included. Check terms of use and anonymity again before sharing. See the manuscript for source attribution.

From this directory run the following commands in order.

```bash
sha256sum --quiet -c SHA256SUMS
python -B verify_aggregates.py
python -B quantiles.py
python -B figures.py
python -B paper_tables.py
bash paper/build.sh
```

The verifier uses standard Python. Plotting requires Matplotlib. Building requires latexmk, Tectonic or pdfLaTeX and BibTeX with the usual ACL packages. Rebuilding may change typesetting and PDF metadata. Preserve a copy if exact byte validation is needed.

A and C are previously examined samples. E contains the single confirmatory sign test. M is a subset of E used only for the conditional diagnostic. P1 and P2 use the same C subset. O transfers the policies across datasets. G evaluates two other fits on E. Only E carries a joint reversal decision. CSV lines use a header on line 1. A is a declared type match, V a valid type match, Y strict agreement, W a valid error and I invalidity. AV and VY denote nested differences. The reported per-policy point estimates follow ascending seed order. In effects tables, est is the fixed-policy estimate. lo and hi are ordinary 95% paired percentile bounds. adjlo and adjhi are the 97.5% bounds for the two primary contrasts. The last three columns count signs of policy-level differences. Blank cells in a stratum of size zero indicate no estimate.

LEDGER.csv supplies exact hash and row or field locators. Its original analysis commands document provenance. Those commands need the authorized research checkout and private inputs. The included verifier independently checks count identities and transition margins, control algebra, first-divergence agreement and the sign rule. Aggregates do not identify the original pairing across all arms or support complete reconstruction of episode resamples. No private scoring logs are embedded.

The paired bootstrap histogram in ablation_bootstrap.csv contains one row per distinct pair of signed sums. Multiplicity recovers 20,000 paired draws per cohort. Run quantiles.py to reproduce the reported 95% and 97.5% bounds for both gains and their difference without individual data. Redrawing samples requires the protected episode outcomes.

# Evidence and provenance

The panel is the adaptation-side Q2 folder in v9. Prompt Q2 names one serialization on this same panel. Each episode contributes exactly one decision. No sealed test data entered this study.

| Run | Private source class | Expected | Found | Recomputed or checked | Trial rows in release |
|---|---|---:|---:|---:|---:|
| V9 | Sixteen v9 step-3000 evaluations, Q1–Q9 only, F | 57,600 | 57,600 | 57,600 | 57,600 |
| GR | 20261230T100742Z-a21e Q3–Q7, F and G | 64,000 | 64,000 | 64,000 | 64,000 |
| RN | 20261230T160011Z-c8d4 R/N, F | 1,312 | 1,312 | 1,312 | 1,312 |
| Historical F reference | V9 Q3–Q7 within GR archive | 32,000 | 32,000 | 32,000 | 0 additional |

No new generations in P0. V9 selection excludes XT, Ts and 32 development replies per continuation (12,800 other prompts and 512 development checks across 16 adapters). GR omits 256 smoke and 1,600 timing replies. RN omits 32 smoke replies. All eight parent pairs were retained. Raw R/N scores match the frozen SHA-256 903a6dbdb24786c9a28d6bc1300433e22177a326069c0d2ec0234637fe0d1b76.

All 192 RN and 8,000 GR production shards passed seal checks. Stored scores, references, adapter switches, decoded suffixes, archived input signatures and v9 hashes were checked locally. The original 50,000 RN and 40,000 GR bootstrap estimates were reproduced before new analyses. The reference reconciliation table counts overlap with v9. In the original free-to-free comparison 26,987 of 32,000 suffixes matched exactly. Layout changed across runs. Preserve both estimates separately.

## Disclosure boundary

All 13 requested P0 items are represented here. The requested trial filename uses the word anonymized. These are disclosure-minimized indicator multisets. No claim of irreversible anonymization is made. Public prior case indices, rare events, per-screen lengths and full prediction trajectories can identify cases by linkage. See linkage_audit.csv for counts of distinct and singleton profiles. The private mapping uses independent random 96-bit tokens across the panel. It and the ordered trial keys remain restricted. Released records are sorted by categorical cells and indicators only. No public case key joins records across conditions, arms, parents or runs. The same restriction applies to P1.

Grouped lengths and tap counts, joint transition counts by seed, empirical switch histograms, repair tables and numerical draws replace sensitive fields. The examples give observed binary pairs with class counts. The episode rows, names, labels, input text and IDs, coordinates, screenshots, accessibility records, device records, raw replies, model files and logs are excluded. No current target or post-decision evidence was used in previous-action rendering. The original 470 taps have zero verified agent-observable outcome annotations. O and NO are unavailable. No success label was imputed.

Local converted-record metadata identifies Apache-2.0 and also mentions a non-commercial-use note in the paper datasheet. This package contains study-authored code, statistics and invented illustrations. It grants no right to redistribute the source dataset, third-party assets, tokenizer or model checkpoints. Source terms must be checked separately before any such distribution. No private archive is assumed to be remotely backed up.

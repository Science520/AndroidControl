# Representation extraction report

Observed pilot: 41 unique images, 41 exact source instructions, 92 region vectors and 35 consecutive state-difference vectors across five episodes. All vectors have2048 dimensions. Global/text/region vectors are L2-normalized float32. Five episode means are also saved. No failures or nonfinite vectors in the successful extraction run.

Encoder: verified frozen Qwen2.5-VL-3B-Instruct native vision tower/merger and text decoder, revision66285546d2b821cf421d4f5eb2576359d3770cd3. It is a reused feature baseline, not a separately validated contrastive retrieval model. Vision averages merger tokens; text masked-means final decoder states. No teacher action/target/tree/human annotation enters these inputs. Text limit256 tokens and truncation flags are recorded. Semantic distances are uncalibrated.

Processor: batches4, BF16 SDPA, original resolution recorded, global min64*28*28/max256*28*28 pixels, region max128*28*28. Region representations comprise82 fixed top/bottom partitions plus10 valid publisher UI-element crops. Fixed partitions are not detected UI elements; source boxes do not verify functional clickability. Invalid source geometry is skipped and counted, never clamped. Source layout bounds/counts are retained separately. No dedicated entity/attribute extractor or learned action-conditioned temporal encoder was implemented; raw action metadata accompanies visual deltas.

Model/feature stage: 24.66 s; 1.66 unique screenshots/s including model construction and all feature types, excluding Python startup and weight-hash I/O. Peak allocated7.17 GiB; reserved7.66 GiB. Worker wall time was approximately92 s including verification/imports. This41-example workload cannot establish large-scale throughput.

Outputs are sharded NPZ with hash-checked image-batch resume and final memory-mappable NPY arrays in runs/representations_v1. Text/region stages restart from frozen inputs after a failure; they do not yet have per-batch resume checkpoints. representation_manifest.json points to the immutable output manifest. Search uses a stored NPY matrix plus sklearn exact cosine neighbors, bounded to top5 links per node. It is not a million-example ANN index; add a pinned FAISS/HNSW backend and shard-level load tests before claiming that scale.


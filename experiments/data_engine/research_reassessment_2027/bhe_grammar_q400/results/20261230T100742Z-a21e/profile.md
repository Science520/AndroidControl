# Technical profile, 30 December 2026 UTC

The smoke check sealed 256 replies and the timing pilot sealed 1,600. Neither set was scored. Pilot warm batches yielded 3.47899 free and 3.33445 grammar replies per GPU-second (736 replies and 92 batches per mode). Peak allocated and reserved memory were 9.128 and 9.207 GiB respectively. At 32,000 replies per mode the predicted generation charge was 5.221 GPU-hours. Including pilot-style setup, I/O, synchronization and holder verification, the approximate budget was 5.4 production GPU-hours. This estimate preceded scoring.

The current pod assigned four A100-SXM4-80GB devices. Two had unrelated workload and were left untouched. Only two verified single-holder devices were used, each with a 39 GiB allocator limit. The scheduler did not expose a remaining billing-hour quota. The supervisor timeout is 36,000 seconds per worker. The same batch size of eight passed both pilots. No resource purchases, training or external transfers occurred.

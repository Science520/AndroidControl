# Qualification of the first restoration-check failure

The smoke process completed successfully at08:19:47Z. The first controller and EXIT-trap idle checks raised an error; the independent watchdog recorded a verified idle state at08:19:50Z. Controller v1 overwrote its earlier unsuccessful GPU sample when recording recovery, so the precise failed memory/utilization/process observation is unavailable. A transient telemetry reading is a hypothesis, not an established diagnosis. Original exception logs and the successful recovery receipt remain preserved; no missing sample is fabricated.

Controller v2 stores every verification attempt under a unique immutable filename, requires two consecutive idle samples and serializes recovery. The frozen training/data/model protocol is unchanged. B1 does not reuse the smoke adapter.

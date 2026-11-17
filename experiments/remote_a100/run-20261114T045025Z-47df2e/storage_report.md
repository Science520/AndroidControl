# Storage quota gate: blocked

Actual destination: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/runtime/models`.

The requested `df /cpfs01/projects-HDD` examines the container overlay (about 3.1 TiB free), not the intended model filesystem. `findmnt -T` at the exact destination identifies GPFS `cpfs01[/projects-HDD/cfff-a2c078b2901c_HDD/shuhan]`, mounted at the user subtree. Exact-destination df reports about 84 TiB free. Latest statvfs: 92,190,697,062,400 available bytes and 903,898,836 available inodes. These are shared filesystem values, **not remaining personal quota**.

UID/GID 19128 (shuhan); no additional groups. A unique small probe was created, fsynced, read and removed at the exact model destination successfully. Only the pre-existing empty `.download.lock` exists there; no weight files, verified snapshots or partial weight downloads were found.

`quota`, `lfs`, `mmlsquota`, `beegfs-ctl` and `xfs_quota` are absent from PATH. Standard quota client paths, including `/usr/lpp/mmfs/bin/mmlsquota`, are absent. Thus user, group and GPFS fileset limits and remaining allowance cannot be verified here. No quota attestation was fabricated. Public model metadata was fetched without transferring weights.

## Required available quota

| Selected models | Repository bytes | Reserve | Required remaining bytes | Required GiB |
|---|---:|---:|---:|---:|
| Qwen 3B first | 7,520,918,095 | 10,737,418,240 | 18,258,336,335 | 17.00 |
| All four | 66,293,746,878 | 10,737,418,240 | 77,031,165,118 | 71.74 |

An administrator must confirm current remaining writable quota for this exact destination, including applicable user/group/fileset limits (or explicitly confirm which limits do not apply), with observation timestamp and evidence. The existing downloader requires a statement no older than 24 hours: confirmed_by, evidence, observed_at, destination, available_bytes. No template has been represented as a valid statement. If only Qwen 3B fits, prioritize it and retain the 10 GiB reserve. No weight download is authorized to pass this failed gate.

Evidence: `storage_evidence.json` and `storage_destination_evidence.json`. The first contains the user's exact parent-path probes; the second resolves the actual mounted destination.

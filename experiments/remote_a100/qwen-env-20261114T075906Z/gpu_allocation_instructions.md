# GPU allocation required; no scheduler command verified

No srun/salloc/sbatch/squeue, qsub or bsub executable, or standard Slurm/PBS/LSF configuration was found in this container. This does not establish that the hosting cluster has no scheduler. No site-specific account, partition, queue or approved submission endpoint is available in this workspace, so a working scheduler command cannot honestly be supplied.

Request one exclusive NVIDIA A100 from the administrator/platform allocation interface for this remote instance, specifying UUID, start/end time and allocation identifier. Ask which approved scheduler/queue or platform console manages this instance. If allocation is already managed externally, obtain its reference and dedicated GPU UUID. Free VRAM alone is not allocation evidence. Do not stop a genuine research worker to satisfy this request.

After a dedicated allocation exists, create an owner-only JSON file under science with these actual fields (this is a schema, not allocation evidence):

```json
{"gpu_uuid":"GPU-actual-allocated-uuid","authorized_by":"actual allocator","allocation_id":"actual reservation identifier","expires_at":"actual ISO-8601 timestamp with timezone","exclusive":true}
```

The launcher requires that explicit UUID, checks expiration, refuses an occupied GPU via nvidia-smi, checks a single visible A100, and never terminates another process. It cannot independently authenticate an external reservation; the supplied allocation must be genuine. Run within the allocated host/container.

Original holders remain under their existing pancancer controller's suspension/restoration ownership. No holder has been altered by this preparation task, and no restoration is due from it. If holders later resume and occupy the granted GPU, stop here and inspect original ownership/configuration before a separate authorized holder-only lifecycle; these scripts never stop or replace them.

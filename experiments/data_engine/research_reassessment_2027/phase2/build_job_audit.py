"""Read-only audit of every job in lease masked-input-seeds23-20261125. Writes job_completion_audit.json."""
import json,os,collections,pathlib,hashlib
ROOT=pathlib.Path(__file__).resolve().parents[4]; L=ROOT/'experiments/gui_factory/leases/masked-input-seeds23-20261125'; R=ROOT/'experiments/data_engine/research_reassessment_2027/lora/runs'
rd=lambda v,n=4: None if v is None else round(v,n)
res=json.load(open(L/'multi_child/result.json')); spec={j['name']:j for j in json.load(open(L/'multi_child/spec.json'))['jobs']}
lease=json.load(open(L/'lease.json'))
audit={"lease":L.name,"lease_id":lease['lease_id'],"lease_owner":lease['owner'],"lease_timeout_seconds":lease['resource_estimate']['runtime_seconds'],"adapter_child":json.load(open(L/'child.json')),"watchdog":json.load(open(L/'watchdog.json')),
       "watchdog_log":open(L/'watchdog.log').read().strip(),"released":json.load(open(L/'released.json')),"holder_suspended_at":json.load(open(L/'holder-suspended.json')).get('at'),
       "adapter_result_at":res['at'],"all_jobs_succeeded":res['all_jobs_succeeded'],"all_process_groups_gone":res['all_process_groups_gone'],"refused_gpus":res['refused_gpus'],"jobs":{}}
for k in ('lease_owner','adapter_child','watchdog'): audit[k+'_alive_now']=os.path.exists(f"/proc/{audit[k]['pid']}") and open(f"/proc/{audit[k]['pid']}/stat").read().rsplit(')',1)[1].split()[19]==str(audit[k]['start_ticks'])
for j in res['jobs']:
    n=j['name']; d=R/n; a={k:j[k] for k in('state','exit_code','timed_out','violation','gpu_index','gpu_uuid','pgid','started','ended','runtime_seconds','peak_gpu_memory_mib','mean_gpu_utilization')}
    a['identity']=j['identity']; a['timeout_seconds']=spec[n]['timeout_seconds']
    try: os.killpg(j['pgid'],0); alive=True
    except ProcessLookupError: alive=False
    except PermissionError: alive='pgid reused by another user'
    a['process_group_alive_now']=alive
    f=sorted(os.listdir(d)); a['checkpoints']=[x for x in f if x.startswith('checkpoint')]; a['files']=[x for x in f if not x.startswith('checkpoint')]
    a['training_log_rows']=sum(1 for _ in open(d/'training.jsonl')); a['exposure_rows']=sum(1 for _ in open(d/'exposures.jsonl'))
    for ev in('validation','probe_labelled'): a[f'prediction_rows_{ev}']=sum(1 for _ in open(d/f'predictions_{ev}.jsonl')) if (d/f'predictions_{ev}.jsonl').exists() else 0
    c=json.load(open(d/'config.json')); a['config']={k:c[k] for k in('model_revision','source_code_sha256','data_manifest_sha256','schedule_sha256','final_test_used','visible_gpu')}
    if (d/'result.json').exists():
        r=json.load(open(d/'result.json')); a.update(result_completed=r['completed'],condition=r['condition'],mode=r['mode'],seed=r['seed'],optimizer_steps=r['optimizer_steps'],image_exposures=r['image_exposures'],nonpadding_tokens=r['nonpadding_tokens'],supervised_tokens=r['supervised_tokens'],
                 training_loss_first_50=rd(r['training_loss_first_50_mean']),training_loss_last_50=rd(r['training_loss_last_50_mean']),validation_loss_curve=[[x['step'],rd(x['validation_loss'])] for x in r['validation_loss_curve']],validation_loss_final=rd(r['final_validation_loss']),
                 train_seconds=rd(r.get('train_seconds'),0),total_seconds=rd(r.get('total_seconds'),0),peak_torch_memory_gib=rd(r['peak_gpu_memory_bytes']/2**30,2))
        for ev in('validation','probe_labelled'):
            m=r['metrics'][ev]; a[ev]={k:rd(100*m[k],1) for k in('step_accuracy','action_type_accuracy','balanced_accuracy','macro_f1','strict_validity')}|{'n':m['n'],'pointer_error_median':rd(m['coordinate_error_median'],3),'pointer_error_mean':rd(m['coordinate_error_mean_when_both_pointer'],3)}
    lg=open(L/f'multi_child/{n}.log',errors='replace').read(); a['log_last_line']=lg.strip().splitlines()[-1][:120]; a['log_error_lines']=[l[:160] for l in lg.splitlines() if 'Traceback' in l or 'CUDA out' in l or 'Error:' in l]
    full=a.get('mode')=='run' and a['optimizer_steps']==2000 and a['image_exposures']==8000 and a['exposure_rows']==8000 and a['prediction_rows_validation']==690 and a['prediction_rows_probe_labelled']==600 and 'checkpoint-02000' in a['checkpoints']
    smoke=a.get('mode')=='smoke'
    a['verdict']=('completed' if full else 'completed (smoke test only, not an experiment)' if smoke and j['exit_code']==0 and a.get('result_completed') else 'NOT COMPLETE') if j['state']=='exited' and j['exit_code']==0 and not j['timed_out'] and not j['violation'] and a.get('result_completed') else 'NOT COMPLETE'
    audit['jobs'][n]=a
bad=n_=0
for l in open(L/'multi_child/gpu_samples.jsonl'):
    s=json.loads(l);n_+=1;c=collections.Counter(p['gpu_uuid'] for p in s['gpu_processes']); bad+=any(v>1 for v in c.values()) or any(u not in s['running'].values() for u in c)
audit['gpu_samples']={'samples':n_,'samples_with_more_than_one_process_per_gpu_or_unassigned_process':bad}
audit['summary']=collections.Counter(a['verdict'] for a in audit['jobs'].values())
json.dump(audit,open(pathlib.Path(__file__).parent/'job_completion_audit.json','w'),indent=1)
for n,a in audit['jobs'].items(): print(n,'|',a['verdict'],'|',a.get('nonpadding_tokens'),a.get('training_loss_last_50'),a.get('validation_loss_final'),a.get('validation'),a['runtime_seconds'],a['peak_gpu_memory_mib'],a.get('peak_torch_memory_gib'),a['mean_gpu_utilization'],a['process_group_alive_now'],a['log_error_lines'][:1],a['config']['schedule_sha256'][:8],a['config']['source_code_sha256'][:8])
print({k:audit[k] for k in audit if k.endswith('alive_now')},audit['gpu_samples'],dict(audit['summary']),audit['holder_suspended_at'])

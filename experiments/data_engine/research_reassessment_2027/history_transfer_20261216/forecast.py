from design import *
g=get(N/'gate_dev.json')
assert g['pass']
p95=g['common']['latency']['e2e'][1]
forecast=dict(dev_p95_s=p95,serial_p95_scenario_per_9B_card=p95*334*7,
              largest_shard=334*7,batch=7,lease_limit_per_job_s=28000,
              dev_peak_mib=g['peak_mib'],headroom=1-g['peak_mib']/40960)
save(N/'forecast.json',forecast)
log('B9 development latency scenario',forecast)

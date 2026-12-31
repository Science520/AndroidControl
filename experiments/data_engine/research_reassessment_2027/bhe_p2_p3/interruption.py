"""Return evidence audit. A delayed check remains distinct from a controller receipt."""
from study import *
import csv
def evidence(path):
    task=read(path/'task.json');intent=read(path/'intent.json')
    assert digest(path/'task.json')==intent['task']
    i=task.get('physical_slot',task['gpu'])
    card=intent['card']
    assert card==read(D/'assignment.json')[i]
    recovered='physical_slot' in task
    if recovered:
        if 'refresh' in task:folder=D/'refresh'/task['refresh']
        else:folder=D/'recovery'/str(i)
        fresh=folder/RUN/'assignment.json'
        assert digest(fresh)==task['assignment'] and read(fresh)==[card]
        assert read(path/'registration')['pre_interruption']==digest(D/'interruption.seal')
    else:assert task['assignment']==digest(D/'assignment.json')
    if (path/'receipt.json').exists():
        rec=read(path/'receipt.json')
        assert rec['device']==card['uuid'] and rec['start']==intent['start']
        return dict(rec,kind='controller',physical=i,charge_end=rec['epoch'])
    assert task['model']=='q' and task['stage']=='production' and not (path/'done.json').exists()
    # Never construct an original receipt. Require later identity and return verification.
    late=read(path/'delayed.json')
    assert late['device']==card['uuid'] and late['epoch']>intent['start']
    if 'refresh' in task:fs=[D/('util-refresh-'+task['refresh']+'.csv')]
    elif recovered:fs=[D/f'util-resume-{i}.csv']
    else:fs=[p for p in D.glob('util-*.csv') if not p.name.startswith(('util-resume','util-refresh'))]
    # Charge to the first one-second reading after worker memory is released.
    matches=[]
    for f in fs:
        with f.open() as stream:
            for dt,k,util,used in csv.reader(stream):
                if int(k)!=i:continue
                epoch=datetime.datetime.strptime(dt,'%Y/%m/%d %H:%M:%S.%f').replace(tzinfo=datetime.timezone.utc).timestamp()
                if epoch>intent['start']:matches.append((epoch,int(used)))
    drops=[y for x,y in zip(matches,matches[1:]) if x[1]-y[1]>7500]
    assert len(drops)==1
    return dict(late,kind='delayed',physical=i,start=intent['start'],charge_end=drops[0][0],exit_code=None)

def accounting_return(path):
    # No inferred receipt. Charge an upper bound through the last guard failure
    # when isolation was never verified or the release sample is ambiguous.
    if (path/'receipt.json').exists():return evidence(path)
    task=read(path/'task.json');intent=read(path/'intent.json')
    if not (path/'controller.log').exists():return evidence(path)
    assert task.get('refresh') and digest(path/'task.json')==intent['task']
    i=task['physical_slot'];assert intent['card']==read(D/'assignment.json')[i]
    assignment=D/'refresh'/task['refresh']/RUN/'assignment.json'
    assert digest(assignment)==task['assignment'] and read(assignment)==[intent['card']]
    trace=path/'controller.log'
    assert 'unassigned CUDA context' in trace.read_text() and not (path/'done.json').exists()
    verified=False
    for f in ('emergency.json','delayed.json'):
        if (path/f).exists():
            r=read(path/f)
            assert r['device']==intent['card']['uuid'] and r['same_identity'] and r['contexts_restored'] and min(r['util'][-2:])>0
            verified=True
    return dict(kind='later_upper' if verified else 'unconfirmed_upper',physical=i,start=intent['start'],
                charge_end=trace.stat().st_mtime,exit_code=None,contexts_restored=verified,same_identity=verified)

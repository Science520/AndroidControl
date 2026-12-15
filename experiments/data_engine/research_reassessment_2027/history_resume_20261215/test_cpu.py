"""No generation. Exercise the scorer using historical and synthetic fixtures."""
from protocol import *
from audit import selftest
from replicate import Near
from experiment import Log,cases,payload,PRIVATE
from score import align,compare,archived_later

def rejects(f,*args):
    try: f(*args)
    except (AssertionError,ValueError): return
    raise AssertionError('invalid input accepted')

def main():
    selftest()
    for name,value in [('U','The action log is unavailable.'),('R','Earlier actions occurred. Their details are unavailable.')]:
        assert prompt('g',name)=='Goal: g\nPrevious actions:\n'+value+'\nChoose the next action.'
        rejects(prompt,'g',name,[dict(action='home')])
    assert prompt('g','D')==T.user_text(dict(goal='g'),'goal')
    assert prompt('g','N')==prompt('g','I2',[])
    assert prompt('g','Full',[dict(action='wait')]*6).endswith('6. {"action":"wait"}\nChoose the next action.')
    assert prompt('g','Full',[dict(action='wait')]).splitlines()[2]==R.split('.')[0]+'.'
    log=Log()
    assert controller(log.flag,matched=False)=='U' and controller(log.flag)=='U'
    log.start()
    assert controller(log.flag)=='S2'
    log.committed(dict(action='wait'))
    log.truncate()
    assert not log.buffer and controller(log.flag)=='R2' and controller(log.flag,matched=False)=='R'
    rejects(controller,'gold')
    for s in ['{"action":"wait","action":"wait"}','{"action":"home","extra":1}','{}','null',
              '{"action":"click","x":true,"y":0}','{"action":"click","x":NaN,"y":0}']:
        assert not parse(s)
    assert to_unit('{"action":"click","x":500,"y":1000}')==dict(action='click',x=.5,y=1.)
    assert not to_unit('{"action":"click","x":1001,"y":1}')
    assert not to_unit('{"action":"click","x":0.5,"y":1}')
    for x in (.14,.141):
        assert classify(T.dumps(dict(action='click',x=x,y=0)),dict(action='click',x=0,y=0))[0]==(x<=.14)
    req=[dict(id='a',sha='x',text='a'),dict(id='b',sha='y',text='b')]
    out=[dict(id=r['id'],seed=1,sha=r['sha'],text_hash=sha(r['text']),raw='?') for r in req]
    assert align(out[::-1],req,1)=={'a':'?','b':'?'}
    for x in [out[:1],out+out,[out[0],dict(out[1],seed=0)],[out[0],dict(out[1],text_hash='')]]:
        rejects(align,x,req,1)
    idx=Near()
    idx.add(0)
    assert all(idx.hit(b) for b in (0,1,1<<255,(1<<220)+(1<<90),(1<<86)+1)) and not idx.hit(7)
    print('PASS prompt isolation, truncation, parser, coordinates, result join and near matches')
    v=cases('pilot')
    assert payload('pilot',v)==get(PRIVATE/'pilot.json')
    a=archived_later(v)
    a['R']=a['D']
    a['U']=a['N']
    z=compare(v,a,'pilot')
    assert z['groups']['interrupted']['contrasts']['R-U']['accuracy']['sum']==323
    assert z['primary_partition']['any_launch']['sum']==222
    for ph,k in [('detail','F'),('full','Full')]:
        t=cases(ph)
        assert [x['source_id'] for x in v]==[x['source_id'] for x in t]
        assert payload(ph,t)==get(PRIVATE/f'{ph}.json')
        assert all(len(x['history'])==(x['step_id'] if ph=='full' else min(3,x['step_id'])) for x in t)
        a[k]=a['D']
        assert compare(t,a,ph)['groups']['interrupted']['contrasts'][k+'-R']['accuracy']['sum']==0
    print('PASS pilot replay and both log scopes using archived fixtures')
    v=cases('confirm')
    assert len(v)==2000 and payload('confirm',v)==get(PRIVATE/'confirm.json')
    assert all(x['policy']==('R2' if x['step_id'] else 'S2') for x in v)
    poisoned=[dict(x,target=None,step_instruction='HIDDEN',AX='HIDDEN') for x in v]
    assert payload('confirm',poisoned)==payload('confirm',v)
    fake=[dict(step_id=j,episode_id=e,policy='R2' if j else 'S2',target=dict(action='wait') if j else dict(action='open_app',app_name='a')) for e in range(8) for j in [0,1]]
    y={k:[['invalid']*len(fake)]*3 for k in ('U','U2','N','D')}
    y['flag']=[[T.dumps(z['target']) for z in fake]]*3
    fit=compare(fake,y,'confirm')
    assert fit['required_launch_transitions']['N']['enter_launch']['gains']==24
    result=fit['groups']
    assert result['balanced']['contrasts']['route-D']['accuracy']['sum']==0
    assert result['interrupted']['contrasts']['flag-U2']['accuracy']['pp']==100
    assert result['required_launch_start']['contrasts']['flag-D']['suppressed_gold_launch']['pp']==-100
    print('PASS cohort prompts, target isolation and synthetic flag-policy endpoints')

if __name__=='__main__': main()


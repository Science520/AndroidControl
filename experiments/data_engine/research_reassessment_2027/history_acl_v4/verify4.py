from score4 import *
from estimates import *
def test():
    x=np.zeros((4,3,3,10))
    assert all((v==0).all() for v in contrasts(x).values())
    x[:,:,2,6]=x[:,:,2,9]=1
    assert (contrasts(x)['theta']==1).all()
    assert (contrasts(x[:,:,::-1])['theta']==-1).all()
    x[:,:,2,9]=0;x[:,:,2,7]=1
    assert (contrasts(x)['theta']==0).all() and (contrasts(x)['75.T.lex']==1).all()
    x[1,0,0,0]=np.nan
    try:contrasts(x)
    except AssertionError:pass
    else:raise ValueError
    y=dict(action='click',x=.5,y=.3)
    ys=[y,dict(y,action='long_press'),dict(action='scroll',direction='left'),dict(action='type',text='中"\\🍵'),dict(action='open_app',app_name='A'),*[dict(action=k) for k in ['home','wait','back']]]
    for v in ys:
        for o in 'ak':
            obj=rename(v,o)
            raw=json.dumps(dict(reversed(list(obj.items()))),ensure_ascii=True,indent=2)
            assert score(raw,o,v)['Y']==1
            assert score(raw,o,v,True)['I']==1
            assert score(raw,'ak'[o=='a'],v)['wrong']==1
            miss=score(json.dumps({KEYS[o]:v['action']}),o,v)
            assert miss['M']==int(v['action'] in needs)
    for raw in ['{}','[2]','{"action":"click","x":null,"y":0}','{"action":"click","x":1.01,"y":0}','{"action":"click","x":true,"y":0}','{"action":"click","action":"click"}','{"action":"click","kind":"click"}','{"action":"other"}','*','{"action":"wait","x":0}']:
        z=score(raw,'a',y)
        assert z['I']==1 and z['M']==0 and z['Y']+z['W']+z['I']==1
    assert score('{"action":"click"}','a',y)['M']==1
    assert score('{"action":"click","x":0,"y":0}','a',y)['W']==1
    assert score('{"action":"click","x":0.63,"y":0.3}','a',y)['Y10']==0
    assert render(dict(goal='kind action',history=[]),'Haab')==render(dict(goal='kind action',history=[]),'Hkab')
    assert 'none' not in render(dict(goal='a',history=[]),'D-ab')
    assert all(len(read(Q/f))==n for f,n in [('gate',1200),('matched',2884),('Nb',5620),('Np',5620),('Eb',4900)])
    print('PASS diagonal reverse lexical null missing validity Unicode schemas contracts geometry and input sizes')
if __name__=='__main__':test()

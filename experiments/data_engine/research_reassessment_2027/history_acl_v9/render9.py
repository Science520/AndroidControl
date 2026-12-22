"""Manipulate displayed records only. The answer binding and labels are shared."""
from common4 import *
import random
TRAIN=dict(status='ok',note='done',source='user',id=3,timestamp=12,confidence=0.9)
HELD=dict(result='done',comment='ok',step=4,duration=2)
SPECIFIC={'click':('button','left'),'long_press':('hold_ms',500),'scroll':('speed','fast'),
          'open_app':('mode','normal'),'type':('submit',False),'back':('count',1),'home':('page',1),'wait':('seconds',1)}
REQUIRE='For click and long_press include x and y, for scroll include direction, for type include text, for open_app include app_name, and for back, home and wait include no arguments.'
B={'B1':'Pee','B2':'Fee','B3':'Gee','B4':'Uee','B5':'Vee'}
C=dict(zip(['Q'+str(i) for i in range(1,13)],['Hee','Hke','Tee','Taa','Tke','Iee','Xaa','Uee','Vee','Pee','Fee','Mee']))
DEV={'d1':'Hee','d2':'Hke'}
BASELINES={m+str(j):'T'+k+'e' for m in 'gl' for j,k in enumerate('ekek')}
CELLS={**B,**C,**DEV,**BASELINES}
def possible(x):return any(y['action'] in ('click','long_press') for y in x['history'])
def record(item,h,form,rng,prose=False):
    ty=item['action']
    if form=='Z':form='T' if rng.randrange(2)==0 else 'I'
    a=rename(item,h)
    if form in 'TM':a={KEYS[h]:ty}
    elif form in 'IUXV':
        key,val=(rng.choice(list(TRAIN.items())) if form=='I' else rng.choice(list(HELD.items())) if form=='U' else ('status','ok') if form=='X' else SPECIFIC[ty])
        assert key not in a
        a[key]=val
    elif form=='P' and ty in ('click','long_press'):del a['y']
    elif form in 'FG':
        args=', '.join(k+'='+T.dumps(v) for k,v in item.items() if k!='action') if form=='G' else ''
        return ty+'('+args+')'
    elif form=='S':
        pairs=list(a.items());rng.shuffle(pairs)
        y=json.dumps(dict(pairs),ensure_ascii=False,separators=(', ',': '))
        assert json.loads(y)==a
        return y
    if prose:return ' and '.join(k+' is '+T.dumps(v) for k,v in a.items())+'.'
    return T.dumps(a)
def make(x,spec,seed,prose=False,required=False):
    f,h,o=spec
    if f=='D':return render(x,'D-'+o+'b')
    text=render(x,'H'+h+o+'b')
    rng=random.Random(seed)
    for j,item in enumerate(x['history'],1):
        prefix='\n%d. '%j
        src=prefix+T.dumps(rename(item,h))+'\n'
        assert text.count(src)==1
        text=text.replace(src,prefix+record(item,h,f,rng,prose)+'\n')
    if f=='M':text=text.replace('Previous actions:\n','Previous actions:\nLog entries (not executable):\n',1)
    if required:
        a,b=text.rsplit('Choose the next action.',1)
        text=a+REQUIRE+'\nChoose the next action.'+b
    return text
def present(x,c):
    spec=CELLS[c]
    return make(x,spec,sha('v8|'+spec+'|'+x['source_id']),c in ('Q2','g2','g3','l2','l3'),c.startswith('l'))
def inference(groups):
    for folder,cells in groups:
        a=[x for _,x in dev()][:16] if folder=='dev' else read(Q/'R.cases')
        for i,x in enumerate(a):
            for c in cells:
                if CELLS[c][0]=='P' and not possible(x):continue
                yield folder,i,x,c
def blocks(n):
    if n==1380:return [(0,1380,12)]
    if n==3596:return [(0,1380,12),(1380,2484,8),(2484,2488,4),(2488,3592,8),(3592,3596,4)]
    if n==3351:return [(0,3336,8),(3336,3351,3)]
    raise ValueError(n)

CORE=['Q'+str(i) for i in range(1,10)]
NEW=['D','Hs','Ts','XT','X1','X2','C1','C2']
CELLS.update({c:'Hee' for c in NEW})
RENAMES=dict(text='content',app_name='app',direction='dir',x='px',y='py')
def system9(system):
    for key,new in RENAMES.items():
        assert '"'+key+'"' in system
        system=system.replace('"'+key+'"','"'+new+'"')
    return system

def row9(item,h,f,rng):
    if f in 'HITZS' and len(f)==1:return record(item,h,f,rng)
    a=rename(item,h)
    if f=='So':
        return T.dumps(json.loads(record(item,h,'S',rng)))
    if f=='Ts':a={KEYS[h]:item['action']}
    if f in ('Ts','Sw','SC'):return json.dumps(a,ensure_ascii=False,separators=(', ',': '))
    if f=='XT':
        if 'x' in a:a['direction']='up'
        else:a['x']=0.35
    elif f=='X1':
        a=dict([list(a.items())[0],('status','ok'),*list(a.items())[1:]])
    elif f=='X2':
        a['status']='v'+str(rng.randrange(10000,100000))
        a['note']='n'+str(rng.randrange(10000,100000))
    else:raise ValueError(f)
    return T.dumps(a)

def render9(x,f,h,o,seed):
    if f=='D':return render(x,'D-'+o+'b')
    text=render(x,'H'+h+o+'b')
    rng=random.Random(seed)
    for j,item in enumerate(x['history'],1):
        prefix='\n%d. '%j
        src=prefix+T.dumps(rename(item,h))+'\n'
        assert text.count(src)==1
        text=text.replace(src,prefix+row9(item,h,f,rng)+'\n')
    return text

def eval9(x,c,frame):
    if c in ('C1','C2'):frame=system9(frame)
    if c in NEW:
        f=dict(D='D',Hs='S',C1='H',C2='D').get(c,c)
        text=render9(x,f,'e','e',sha('v9|'+c+'|'+x['source_id']))
    else:text=present(x,c)
    return frame.replace('V4_PLACEHOLDER',text)

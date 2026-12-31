"""Only invented events are used by the stand-alone example."""
import json
TAPS=('click','long_press')
MODES=['R','Q4','IN','OUT','TJ','TP','N']
LINE='\n   {"status":"ok"}'

def compact(a):
    return json.dumps(a,ensure_ascii=False,separators=(',',':'))

def event(item,h,label=None):
    raw=compact(item)
    k=item['action']
    assert 'status' not in item and h in MODES
    if h=='IN':return raw[:-1]+',"status":"ok"}'
    if h=='OUT':return raw+LINE
    if h=='Q4':return compact(dict(action=k))
    if k in TAPS:
        assert set(item)=={'action','x','y'}
        if h=='TJ':return compact(dict(action=k))
        if h=='TP':return k
        if h=='N':
            assert label and '\n' not in label
            return k+' ['+label+']'
    return raw

def history(items,h,labels):
    return '\n'.join(f'{j+1}. '+event(item,h,labels.get(j)) for j,item in enumerate(items))

if __name__=='__main__':
    print('Invented illustration only')
    for h in MODES:
        print(h,history([dict(action='click',x=0.25,y=0.75),dict(action='scroll',direction='up')],h,{0:'Example Button'}),sep='\n')

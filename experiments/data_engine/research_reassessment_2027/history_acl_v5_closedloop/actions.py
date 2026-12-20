"""Bounded actions for the two synthetic, offline fixtures. No model text goes to a shell."""
import re

def command(a,pkg):
    kind=a['action']
    if kind in ('click','long_press'):
        x,y=(round(a[k]*n) for k,n in [('x',1079),('y',2399)])
        if not (0<=x<=1079 and 125<=y<=2320):
            return None
        if kind=='click':return ['input','tap',str(x),str(y)]
        return ['input','swipe',str(x),str(y),str(x),str(y),'800']
    if kind=='scroll':
        x,y={'down':(540,260),'up':(540,2110),'left':(990,1200),'right':(90,1200)}[a['direction']]
        return ['input','swipe','540','1200',str(x),str(y),'420']
    if kind=='type':
        t=a['text']
        if not re.fullmatch(r'[a-zA-Z0-9 .,+:@_-]{1,100}',t):return None
        return ['input','text',t.replace(' ','%s')]
    if kind=='back':return ['input','keyevent','KEYCODE_BACK']
    if kind=='wait':return []
    if kind=='open_app':
        allowed={'com.google.android.contacts':{'contacts','google contacts'},
                 'com.arduia.expense':{'pro expense','expense','pro exp'}}
        if a['app_name'].lower().strip() in allowed[pkg]:return ['reopen']
    return None

"""Paired schedules follow v7. Row-level corruption randomness follows v8."""
from render9 import *
import importlib.util
def schedules(strata,s):
    f=W.parent/'history_acl_v5/schedule.py'
    spec=importlib.util.spec_from_file_location('schedule5',f)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    full=module.make_plans(strata,s)[0]['fixed']
    rng=random.Random(701000+s)
    choices=[0,1]*750
    rng.shuffle(choices)
    rows=[]
    for b,match in enumerate(choices):
        keys=['aa','ak','ka','kk']
        rng.shuffle(keys)
        for (i,_),k in zip(full[6000+4*b:6004+4*b],keys,strict=True):
            rows.append((i,k,(k[0]==k[1])==match))
    return full,rows

def prepare(s):
    from transformers import AutoTokenizer
    tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
    encode=lambda t:tok.encode(t,add_special_tokens=False)
    data=read(W.parent/'history_acl_v7/private/training')
    xs=trainset()
    meta=read(B4/'train.index')
    strata={i:(len(xs[i]['history']),xs[i]['target']['action']) for i,u in enumerate(data) if u}
    assert len(strata)==3999
    full,rows=schedules(strata,s)
    arms=['H','T','I','Z','S','Sw','So','SC']
    plans={arm:[] for arm in arms}
    plans.update(full=full,parent=full[:6000])
    for j,(i,k,alter) in enumerate(rows):
        entry=data[i]['entries']
        u,b=entry[k]
        for arm in arms:
            code=k
            if alter and arm!='H':
                code=arm+'_'+str(j)
                txt=render9(xs[i],arm,*k,sha(f'v8train|{s}|{j}'))
                form=meta[i]['frame'].replace('V4_PLACEHOLDER',txt)
                a=encode(form)
                target=tok.decode(b,clean_up_tokenization_spaces=False)
                if arm=='SC':
                    obj,stop=target.split('<|im_end|>')
                    obj=json.loads(obj)
                    spaced=json.dumps(obj,ensure_ascii=False,separators=(', ',': '))
                    assert json.loads(spaced)==obj
                    target=spaced+'<|im_end|>'+stop
                lab=encode(target)
                assert a+lab==encode(form+target) and len(a+lab)<2048
                if arm!='SC':assert lab==b
                if arm=='T':assert [a,lab]==entry['T'+k]
                if arm=='SC':assert a==entry['Sw_'+str(j)][0]
                entry[code]=[a,lab]
            plans[arm].append([i,code])
    assert all(len(plans[a])==6000 for a in arms)
    for key,obj in [('train',data),('plans',plans)]:put(Q/f'{s}.{key}',dump(obj),True)
    log('verified schedules',s)
if __name__=='__main__':prepare(int(sys.argv[1]))

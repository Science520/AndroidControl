"""Post-gate CPU diagnosis, only on the failed development outputs. No gate or B access for writing."""
from dev_review import *
from transformers import AutoTokenizer
def main():
    assert os.getenv('CUDA_VISIBLE_DEVICES')==''
    gate=get(N/'gate_dev.json')
    assert digest(N/'gate_dev.json')==get(N/'gate_dev_digest.json')['sha256'] and not gate['pass']
    q,proof=validated('dev')
    assert proof==gate['proof']
    tok=AutoTokenizer.from_pretrained(BASE9,local_files_only=True)
    stop=tok.eos_token_id
    other=get(BASE9/'config.json')['text_config']['eos_token_id']
    assert tok.eos_token=='<|im_end|>' and stop==248046 and other==248044 and tok.pad_token_id==other
    assert tok.eos_token in (BASE9/'chat_template.jinja').read_text()
    assert not (BASE9/'generation_config.json').exists()
    cases=get(J/'dev.cases')
    gold=get(J/'dev.gold')
    result=[]; ledger=[]
    for native in [False,True]:
        for name in ['U2','flag']:
            v=dict(interface='native' if native else 'common',arm=name,n=120,chat_stop=0,model_stop=0,
                reached_cap=0,standard_tail=0,extra_turn=0,reasoning_before_stop=0,first_turn_valid=0,
                invalid_json=0,invalid_coord=0,other_schema=0,x_list_missing_y=0,integers_outside_unit=0,click_match=0,click_far=0,click_other_type=0,
                click_invalid=0,named_match=0,wrong_pointer=0,wrong_launch=0,wrong_wait=0)
            for z in cases:
                sid=z['source_id'];truth=gold[sid]
                x=q[key(0,'U2' if name=='U2' else z['policy'],sid),0,native]
                seq=x['suffix']
                assert stop in seq and (seq[-1]==other or len(seq)==96)
                i=seq.index(stop)
                assert other not in seq[:i]
                text=tok.decode(seq[:i],skip_special_tokens=False)
                assert text==x['raw'].partition(tok.eos_token)[0]
                assert replay(x['raw'],truth,native)==(False,'invalid')
                v['chat_stop']+=1
                v['model_stop']+=int(seq[-1]==other)
                v['reached_cap']+=int(len(seq)==96)
                v['standard_tail']+=int(x['raw'][len(text):]==tok.eos_token+'\n')
                v['extra_turn']+=int(248045 in seq[i+1:])
                v['reasoning_before_stop']+=int('<think>' in text or '</think>' in text)
                ok,t=replay(text,truth,native)
                p=to_unit(text) if native else parse(text)
                assert t==p.get('action','invalid') and ok==(bool(p) and T.score(p,truth)[1])
                v['first_turn_valid']+=int(bool(p))
                if not p:
                    try:y=json.loads(text)
                    except ValueError:v['invalid_json']+=1
                    else:
                        if type(y)==dict and y.get('action') in ('click','long_press') and any(
                            type(y.get(k)) not in ((int,) if native else (int,float)) or not 0<=y[k]<=(1000 if native else 1) for k in 'xy'):
                            v['invalid_coord']+=1
                            v['x_list_missing_y']+=int(isinstance(y.get('x'),list) and 'y' not in y)
                            v['integers_outside_unit']+=int(not native and all(type(y.get(k))==int and 0<=y[k]<=1000 for k in 'xy') and max(y['x'],y['y'])>1)
                        else:v['other_schema']+=1
                if truth['action']=='click':
                    v['click_match' if ok else 'click_invalid' if not p else 'click_far' if t=='click' else 'click_other_type']+=1
                if z['policy']=='S2' and truth['action']=='open_app' and ok:v['named_match']+=1
                if not ok:
                    if t in ('click','long_press'):v['wrong_pointer']+=1
                    if t=='open_app':v['wrong_launch']+=1
                    if t=='wait':v['wrong_wait']+=1
                    if not p or t in ('click','long_press') or truth['action'] in ('click','long_press'):
                        ledger.append(dict(id=x['id'],arm=name,native=native,boundary=i,action=t,reference=truth['action']))
            assert sum(v[k] for k in v if k.startswith('click_'))==79
            assert v['first_turn_valid']+v['invalid_json']+v['invalid_coord']+v['other_schema']==120
            result.append(v)
    save(J/'dev'/'first_turn_errors.json',ledger)
    with (N/'dev_first_turn_diagnostic.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(result[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(result)
    print('CPU only, strict first-turn diagnostic. Gate unchanged.',digest(N/'gate_dev.json'))
if __name__=='__main__':main()

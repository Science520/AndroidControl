"""Use saved IDs and tokenizer, no calls to generate or writes to the archive."""
from v2 import *
from stats import independent
def audit(is9):
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    from transformers import AutoConfig,AutoTokenizer,GenerationConfig
    base=BASE9 if is9 else BASE
    tok=AutoTokenizer.from_pretrained(base,local_files_only=True)
    if is9:
        assert tok.eos_token_id==248046 and AutoConfig.from_pretrained(base,local_files_only=True).text_config.eos_token_id==248044
        assert tok.pad_token_id==248044
        dev=list(rows(J/'dev/0.jsonl'));assert len(dev)==480
        data=collections.defaultdict(list)
        arms={key(0,z,x['source_id']):('U2' if z=='U2' else 'flag') for x in get(J/'dev.cases') for z in ['U2',x['policy']]}
        for x in dev:
            seq=x['suffix']
            assert decode(tok,seq,{248044},True)==x['raw'] and not parse(x['raw'])
            i=seq.index(248046)
            t=decode(tok,seq[:i+1],STOP9,True)
            assert t==x['raw'].partition('<|im_end|>')[0]
            data[('native' if x['native'] else 'common')+'_'+arms[x['id']]].append(bool(to_unit(t) if x['native'] else parse(t)))
        counts={k:sum(v) for k,v in data.items()}
        assert counts==dict(common_U2=25,common_flag=24,native_U2=40,native_flag=36)
        result=dict(n=len(dev),chat=248046,text=248044,official_valid=0,first_turn=counts)
    else:
        t=GenerationConfig.from_pretrained(base,local_files_only=True).eos_token_id
        ends=set(t if type(t)==list else [t])
        y=get(J/'A.gold')
        dh=ht=bad=omitted=0
        for s in SEEDS:
            outs={x['id']:x for x in rows(J/f'A/{s}.jsonl')}
            assert len(outs)==7000
            for sid,gold in y.items():
                scored={}
                for a in ('D','H','T'):
                    x=outs[key(0,a,sid)]
                    text=decode(tok,x['suffix'],ends,False)
                    assert text==x['raw']
                    ok,t=independent(text,gold)
                    scored[a]=int(ok)
                dh+=scored['H']-scored['D'];ht+=scored['H']-scored['T']
                if t=='invalid':
                    bad+=scored['H']
                    try:o=json.loads(text)
                    except ValueError:continue
                    omitted+=int(type(o)==dict and set(o)=={'action'} and o['action'] in ('open_app','type','scroll','long_press','click'))
        assert (dh,ht,bad,omitted)==(263,419,367,657)
        result=dict(H_D=dh,H_T=ht,T_only_invalid_net=bad,T_action_only=omitted)
    put(F/('v1_suffix.json' if is9 else 'A_replay.json'),result,True)
    log(result)
if __name__=='__main__':audit(sys.argv[1]=='9')

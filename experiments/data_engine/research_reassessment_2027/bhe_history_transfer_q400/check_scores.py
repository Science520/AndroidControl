"""Independent CPU pass over sealed production rows with synthetic boundary cases."""
from core import *
from independent9 import assess
from corrections9 import score
from transformers import AutoTokenizer
def main():
    assert RUN and os.environ['CUDA_VISIBLE_DEVICES']==''
    y=dict(action='click',x=0.,y=0.)
    checks=[('{"action":"click","x":0.14,"y":0}',False,'1100001'),
            ('{"action":"click","x":0.141,"y":0}',False,'0100000'),
            ('{"action":"click","x":0,"y":0,"extra":1}',False,'0110101'),
            ('{"action":"click","extra":1}',False,'0111100'),
            ('{"action":"click","x":0,"y":0}',True,'0010010'),
            ('{"action":"wait","action":"click"}',False,'0010000'),
            ('{"action":"click","x":false,"y":0}',False,'0110000'),
            ('{"action":"click","x":-0.03,"y":0}',False,'0110000')]
    for s,cap,flags in checks:
        z=checked_score(s,'a',y,cap)
        assert ''.join(str(z[k]) for k in ('Y','A','I','M','extra','truncated','filtered'))==flags
    assert read(D/'manifest.json')['stage']=='sealed'
    meta=read(O/'scoring.json')
    assert digest(D/'production.seal')==meta['seal'] and digest(D/'scores.jsonl')==meta['score']
    assert digest(Q/'Q2.gold')==meta['reference']==read(V/'manifest9.json')['private/Q2.gold']
    for p,h in read(D/'production.seal').items():assert digest(D/p)==h
    gold=read(Q/'Q2.gold');cases=read(Q/'Q2.cases')
    tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
    out={(z['seed'],z['arm'],z['cell'],z['i']):z for z in map(json.loads,(D/'scores.jsonl').read_text().splitlines())}
    assert len(out)==1312
    for p in read(D/'production.seal'):
        b=read(D/p)
        for row in b['rows']:
            i=row['i'];z=out.pop((b['seed'],b['arm'],b['mode'],i))
            eos=row['ids'][-1] in ENDS
            txt=tok.decode(row['ids'],skip_special_tokens=True)
            assert txt==row['text'] and (eos or len(row['ids'])==96)
            y=gold[cases[i]['source_id']]
            for k,v in assess(txt,'a',y,eos).items():
                if k!='click':assert z[k]==v
            assert score(txt,'action',y,eos)==tuple(z[k] for k in ['Y','filtered','M','extra'])
    assert not out
    log('PASS independent redecoding and scoring of 1312 sealed replies and eight synthetic checks')
if __name__=='__main__':main()

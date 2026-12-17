"""Redacted method tables derived from the exact archived conditions and the confirmation manifest."""
from inference import *
import importlib.metadata as md
def main():
    l=read(F/'confirmation_freeze.json')
    assert digest(F/'confirmation_freeze.json')==read(P/'locked.json')['digest']
    assert all(digest(ROOT/k)==h for k,h in l['files'].items())
    for t in ['pilot','confirmation']:
        f=F/(t+'_freeze.json')
        assert digest(f)==f.with_suffix('.sha256').read_text().split()[0] and f.stat().st_mode & 0o222==0
    old=list(csv.DictReader((V2/'development.csv').open()))
    assert len(old)==3 and not read(V2/'gate_dev_v2.json')['pass']
    table('development9.csv',[{k:x[k] for k in ('phase','U2','flag','click','ref','named','launch','states','peak_mib','pass')} for x in old])
    exp=read(F/'exposure.json')
    table('policies.csv',exp['policies'])
    a=read(F/'odyssey.json')
    sel=read(F/'selection.json')
    p=read(F/'precision.json')
    o=dict(ordered=sel['stats']['passed'],eliminated=sel['stats']['excluded_union'],candidates=sel['stats']['train_candidates'],filters=sel['stats']['filters'],ranges=dict(dev=[0,60],initial=[60,1060],A=[1060,2060],B=[2060,3060],C=[3060,4060],V=[4060,4260],E=[4260,4750]),closed=['B','V','B3','B9','C9'],odyssey=a,points=p['normal_approximation'],draws=20000,seed=20261217,quantiles=[.0125,.025,.975,.9875],radius=T.RADIUS,pixels=PIXELS,system=T.SYSTEM,history_limit=3,arms=C_ARMS,fit_seeds=SEEDS,exposure_seeds=SEEDS[:2],checkpoint=2000,base=REV,negative_revision=REV9,decode=DECODE,policy_rule=dict(valid_min=.95,step_min=.40),dev9=dict(valid=114,denominator=120,clicks=24,clicks_out_of=79,launch=5,launch_out_of=19),training_rows=exp['training_rows'],lo_ra=get(A/'runs/goal_history_seed20261125/config.json')['lora'],learning_rate=get(A/'runs/goal_history_seed20261125/config.json')['learning_rate'],components=dict(training=0,visible='one current RGB screenshot, goal and assigned history only'))
    o['sample_prompts']={a:ctext(dict(goal='Example',history=[dict(action='scroll',direction='down'),dict(action='click',x=.2,y=.5)]),a) for a in C_ARMS}
    for c in ('E','O','C'):
        y=read(P/f'{c}.cases' if c!='C' else V2/'private/C.cases')
        hist=[z for x in y for z in x['history']]
        info=read(F/f'{c}_tokens.json' if c!='C' else V2/'C3_tokens.json')
        assert info['sensitivity']==len(y)
        o[c]=dict(records=len(hist),cases=len(y),out_of_range=sum(not T.valid(z) for z in hist),equal_token_count=info['sensitivity'])
    put(F/'design_record.json',o,True)
if __name__=='__main__':main()

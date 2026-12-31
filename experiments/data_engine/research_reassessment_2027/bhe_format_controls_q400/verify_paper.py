"""Run with Python -B. Public files only. Does not create or modify release files."""
import sys,os,hashlib,json,tempfile,itertools,subprocess
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
RUN='20261231T042431Z-1d1f'
O=ROOT/'results'/RUN
P=ROOT.parent/'bhe_history_transfer_q400/results/20261230T160011Z-c8d4/paper_export'
sys.path.insert(0,str(P))
from verify_export import *
import verify_export
from templates import *
def main():
    with tempfile.TemporaryDirectory() as scratch:
        os.environ['MPLCONFIGDIR']=scratch
        run()
def run():
    h=check_hashes(Path(__file__).resolve().parent)
    prior=verify_export.main()
    from plot import data
    from PIL import Image
    here=Path(__file__).resolve().parent
    frozen=json.loads((O/'freeze.json').read_text())
    assert frozen['run']==RUN and frozen['planned']==35952 and frozen['smoke']==272
    assert all(hashlib.sha256((here/p).read_bytes()).hexdigest()==v for p,v in frozen['code'].items())
    for s,order in frozen['orders'].items():
        assert sorted(map(tuple,order))==sorted(itertools.product('SZ',MODES))
    assert event(dict(action='wait'),'OUT')=='{"action":"wait"}\n   {"status":"ok"}'
    assert event(dict(action='scroll',direction='down'),'TJ')==event(dict(action='scroll',direction='down'),'R')
    x=read(O,'trial_scores')
    assert set(x.run)=={'P1'} and len(x)==35952
    assert x.template.value_counts().to_dict()==dict(R=6400,Q4=6400,IN=6400,OUT=6400,TJ=4848,TP=4848,N=656)
    seed=verify_counts(O,x)
    est=check_estimates(O,seed)
    both=pd.concat([prior,seed],ignore_index=True)
    transitions(O,both)
    supplement(O,both)
    f=read(O,'focal');v=read(O,'focal_draws')
    assert len(f)==4 and len(v)==10000
    for r in f.itertuples(index=False):
        tag=r.test[0]
        assert (r.pop,r.left,r.right,r.metric)==dict(L=('tap','TJ','TP','M'),K=('all','IN','OUT','E'))[tag]
        assert r.arm==r.test[2:] and r.kind=='format'
        near([r.boot_lo,r.boot_hi],np.quantile(v[r.test.replace('S-Z','interaction')],[.025,.975]))
        z=est[est.test==r.test].iloc[0]
        near([z.pp,z.lo,z.hi,z.holm,z.flip],[r.pp,r.lo,r.hi,r.holm,r.flip])
    i=read(O,'input_identity')
    assert (i.same_input_trials==16*i.identical).all() and (i.same_input_output_changes<=i.same_input_trials).all()
    assert i.same_input_trials.sum()>0 and (i.n==16*i.screens).all()
    drift=read(O,'anchor_suffix_drift')
    assert drift.groupby('template').n.sum().to_dict()==dict(R=656,N=656,Q4=6400,IN=6400)
    r=read(O,'runtime')
    assert r.rows.sum()==35952+272 and r[r.stage=='production'].rows.sum()==35952
    assert r.return_verified.eq(1).all() and r.exit_code.eq(0).all() and r.active_mean.gt(0).all()
    for name in ['selection','deletion','placement']:
        p=O/'figures'/name
        a=data(name);b=pd.read_csv(p.with_suffix('.csv'))
        pd.testing.assert_frame_equal(a,b,check_dtype=False,rtol=1e-9,atol=1e-9)
        with Image.open(p.with_suffix('.png')) as img:
            assert img.width>=2100 and img.height>500 and img.info.get('dpi')[0]>300
            img.verify()
        pdf=p.with_suffix('.pdf').read_bytes()
        assert pdf.startswith(b'%PDF-') and b'/FontFile' in pdf
    from manuscript import bundle,latex_tables
    summary=json.loads((here/'paper_summary.json').read_text())
    assert summary==bundle()
    assert (O/'tables.tex').read_text()==latex_tables()
    print('PASS P1',h,'hashes, 35952 trials, Holm family, timing, transitions, manuscript and three figure datasets')
if __name__=='__main__':main()

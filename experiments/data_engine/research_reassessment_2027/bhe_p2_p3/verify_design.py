"""Run the public design checks with Python 3.11+ and no external inputs."""
import csv,hashlib,json
from pathlib import Path
import measure
from formats import item,translate,MAP,INV
B=Path(__file__).resolve().parent
R=B/'results'/'20261231T074903Z-c0f1'
def get(f):return json.loads((R/f).read_bytes())
def rows(f):
    with (R/f).open() as stream:return list(csv.DictReader(stream))
def verify():
    assert __debug__
    a,b=map(get,['freeze.json','freeze2.json'])
    assert a['dated']<b['dated']
    assert a['family_slots']==b['family_slots'] and len(set(map(tuple,b['family_slots'])))==14
    assert a['expected']==b['expected']==dict(q=49344,g=63480,e=63480,t=63480)
    assert sum(b['expected'].values())==36*(4*400+2*303)+52*6*57+52*6*457
    for f,h in b['code'].items():
        assert hashlib.sha256((B/f).read_bytes()).hexdigest()==h
    assert [f for f in a['code'] if a['code'][f]!=b['code'][f]]==['infer.py']
    assert { (r['model'],int(r['seed']),r['arm']) for r in rows('model_inventory.csv') }=={
        (m,s,arm) for m in 'qget' for s in range(5116,5124 if m=='q' else 5122) for arm in 'SZ'}
    rem=4102
    for r in rows('selection.csv'):
        rem-=int(r['count']);assert rem==int(r['remaining_unassigned'])
    assert rem==0 and r['reason']=='selected' and int(r['count'])==57
    lens=rows('format_lengths.csv')
    assert len(lens)==96 and len(rows('input_identity.csv'))==528
    for r in lens:
        assert int(r['maximum'])+96<=2048
        assert int(r['n'])==(57 if r['panel']=='B' else 303 if r['cell'] in ['TJ','TP'] else 400)
    smoke=get('technical_checks.json')
    assert sum(z['excluded'] for z in smoke)==1152 and not any(z['differences'] for z in smoke)
    assert get('online/feasibility.json')['environment_successes'] is None
    measure.tests()
    x=dict(action='type',text='Example x "px"')
    assert translate(translate(x,MAP),INV)==x
    assert item(x,'OUT').replace('}\n   {',',')==item(x,'IN')
    print('PASS design, four models, 26 pairs, 14 slots, 239784 planned new replies, fixtures and aggregate input checks')
if __name__=='__main__':verify()

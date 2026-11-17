import pytest
from qwen3b_smoke_test import parse
from protocol import hit
@pytest.mark.parametrize('text',['{"state":"click","x":true,"y":0.5}','{"state":"click","x":NaN,"y":0.5}','{"state":"click","x":1.01,"y":0.5}','{"state":"click","x":250,"y":750}','{"state":"click","x":0.1,"x":0.2,"y":0.5}','```json\n{"state":"click","x":0.2,"y":0.5}\n```','{"state":"click","x":0.2,"y":0.5,"reason":"guess"}','{"state":"abstain","reason":""}','click(250,750)'])
def test_invalid(text): assert parse(text)['state']=='invalid'
def test_pixels():
    a=parse('{"state":"click","x":0.25,"y":0.75}')
    assert hit(a,[99,599,101,601],400,800)
    assert not hit(a,[99,599,100,600],400,800)
def test_boundary_not_clamped(): assert not hit(parse('{"state":"click","x":1,"y":1}'),[0,0,400,800],400,800)
def test_abstention(): assert parse('{"state":"abstain","reason":"not visible"}')['state']=='abstain'

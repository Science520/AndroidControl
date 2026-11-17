import pytest
from protocols import parse,original_pixels,native_to_original
@pytest.mark.parametrize('condition,text',[('A','{"state":"click","x":true,"y":0.5}'),('A','{"state":"click","x":NaN,"y":0.5}'),('A','{"state":"click","x":2,"y":0.5}'),('A','{"state":"click","x":0.2,"x":0.3,"y":0.5}'),('A','```json\n{"state":"click","x":0.2,"y":0.5}\n```'),('B','{"state":"target","box":[0.4,0.2,0.1,0.5]}'),('B','{"state":"target","box":[0.1,0.2,0.1,0.5]}'),('B','{"state":"target","box":[0.1,0.2,0.4]}'),('C','{"state":"click","x":0.2,"y":0.5}'),('C','{"state":"click","x":0.2,"y":0.5,"target_description":""}')])
def test_invalid(condition,text):assert not parse(text,condition)['valid']
def test_point_conversion():assert original_pixels(parse('{"state":"click","x":0.25,"y":0.75}','A'),560,840)==([140.,630.],None)
def test_box_conversion():assert original_pixels(parse('{"state":"target","box":[0.1,0.2,0.4,0.5]}','B'),100,200)==([25.,70.],[10.,40.,40.,100.])
def test_description():assert parse('{"target_description":"blue button","state":"click","x":0.2,"y":0.5}','C')['valid']
def test_no_clamp():assert original_pixels(parse('{"state":"click","x":1,"y":1}','A'),560,840)[0]==[560.,840.]
def test_native_transform():assert native_to_original(336,742,(672,1484),(1080,2400))==[540.,1200.]
def test_abstain():assert parse('{"state":"abstain","reason":"not visible"}','B')['kind']=='abstain'

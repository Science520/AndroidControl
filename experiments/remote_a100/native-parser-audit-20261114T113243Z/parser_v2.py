"""Protocol v2: strict point schema, optional single outer Markdown JSON fence."""
import json,math,re
VERSION='native-processed-point-v2-fence-adapter-1'
FENCE=re.compile(r'\A```json\r?\n(?P<body>[\s\S]*?)\r?\n```\Z')
def unique(pairs):
 obj={}
 for k,v in pairs:
  if k in obj:raise ValueError('duplicate key')
  obj[k]=v
 return obj
def reject_constant(value):raise ValueError('nonfinite JSON constant')
def audit(raw,processed_size,original_size):
 result={'raw_text':raw,'recognized_single_outer_json_fence':False,'normalization_applied':'none','json_valid':False,'parsed_json':None,'output_valid':False,'original_point':None,'error':None}
 try:
  text=raw.strip(' \t\r\n');match=FENCE.fullmatch(text)
  if match:
   body=match.group('body')
   if '```' in body:raise ValueError('nested or multiple fences')
   result['recognized_single_outer_json_fence']=True
  else:body=text
  obj=json.loads(body,object_pairs_hook=unique,parse_constant=reject_constant)
  if type(obj) is not dict:raise ValueError('not a JSON object')
  result['json_valid']=True;result['parsed_json']=obj
  if match:result['normalization_applied']='removed_one_outer_json_fence'
  if set(obj)!={'point_2d'}:raise ValueError('unexpected or missing fields')
  point=obj['point_2d']
  if type(point) is not list or len(point)!=2:raise ValueError('point must contain exactly two coordinates')
  if any(type(v) not in (int,float) or not math.isfinite(v) for v in point):raise ValueError('coordinates must be finite numbers, not booleans')
  pw,ph=processed_size;ow,oh=original_size
  if any(type(v) is not int or v<=0 for v in [pw,ph,ow,oh]):raise ValueError('invalid recorded image dimensions')
  x,y=point
  if not (0<=x<pw and 0<=y<ph):raise ValueError('coordinates outside processed image')
  result['original_point']=[x*ow/pw,y*oh/ph];result['output_valid']=True
 except (ValueError,TypeError,OverflowError) as e:result['error']=str(e)
 return result

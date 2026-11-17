import json,math,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
A=(HERE/'preserved/fixed_prompt.txt').read_text()
B='''Locate the single screen control requested by the instruction in the image.
Return exactly one JSON object, without reasoning or Markdown.
For a target: {"state":"target","box":[0.1,0.2,0.4,0.5]}.
box is [left,top,right,bottom]. All four coordinates must be numbers in [0,1], normalized by the full image width and height, measured from the left and top of the image. Enclose the complete requested control tightly.
If the requested action cannot be grounded from this image, return
{"state":"abstain","reason":"brief reason"}.
Instruction (JSON string): {instruction}'''
C='''Locate the single screen control requested by the instruction in the image.
First identify the visible target using a short description, then give one click point.
Return exactly one JSON object, without reasoning or Markdown.
For a click: {"target_description":"short description of the visible control","state":"click","x":0.5,"y":0.5}.
x and y must be numbers in [0,1], measured from the left and top of the image.
If the requested action cannot be grounded from this image, return
{"state":"abstain","reason":"brief reason"}.
Instruction (JSON string): {instruction}'''
PROMPTS={'A':A,'B':B,'C':C}
def prompt(condition,instruction):return PROMPTS[condition].replace('{instruction}',json.dumps(instruction,ensure_ascii=False))
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate key')
        d[k]=v
    return d
def parse(raw,condition):
    try:
        obj=json.loads(raw,object_pairs_hook=unique,parse_constant=lambda s:(_ for _ in ()).throw(ValueError('nonfinite')))
        if not isinstance(obj,dict):raise ValueError('expected object')
        if obj.get('state')=='abstain':
            if set(obj)!={'state','reason'} or not isinstance(obj['reason'],str) or not obj['reason'].strip():raise ValueError('bad abstention')
            return {'valid':True,'kind':'abstain','value':obj}
        expected={'A':{'state','x','y'},'B':{'state','box'},'C':{'state','x','y','target_description'}}[condition]
        if set(obj)!=expected:raise ValueError('unexpected fields')
        if condition=='B':
            if obj['state']!='target' or not isinstance(obj['box'],list) or len(obj['box'])!=4:raise ValueError('bad box')
            vals=obj['box']
        else:
            if obj['state']!='click':raise ValueError('bad state')
            vals=[obj['x'],obj['y']]
            if condition=='C' and (not isinstance(obj['target_description'],str) or not obj['target_description'].strip()):raise ValueError('bad description')
        if any(isinstance(v,bool) or not isinstance(v,(float,int)) or not math.isfinite(v) or not 0<=v<=1 for v in vals):raise ValueError('invalid normalized coordinate')
        if condition=='B' and not(vals[0]<vals[2] and vals[1]<vals[3]):raise ValueError('unordered or degenerate box')
        return {'valid':True,'kind':'box' if condition=='B' else 'point','value':obj}
    except (ValueError,TypeError,KeyError) as e:return {'valid':False,'kind':'invalid','reason':str(e)}
def original_pixels(parsed,width,height):
    if not parsed['valid'] or parsed['kind']=='abstain':return None,None
    v=parsed['value']
    if parsed['kind']=='box':
        l,t,r,b=v['box'];box=[l*width,t*height,r*width,b*height];return [(box[0]+box[2])/2,(box[1]+box[3])/2],box
    return [v['x']*width,v['y']*height],None
def native_to_original(x,y,processed_wh,original_wh):
    # Only for explicitly declared native absolute-pixel protocols, never autodetected.
    return [x*original_wh[0]/processed_wh[0],y*original_wh[1]/processed_wh[1]]

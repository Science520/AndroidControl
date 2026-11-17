"""Native processed-image continuous pixel coordinates, protocol v1."""
import json
import math
VERSION = 'native-processed-point-v1'
PROMPT = ('Locate the target for this instruction in the image: {instruction}\n'
          'Return only a JSON object with exactly one key, point_2d, containing [x, y]. '
          'Use absolute pixel coordinates in the processed image, whose width is {width} '
          'and height is {height}. The origin is the top-left corner; x increases rightward '
          'and y increases downward. Do not normalize coordinates. Do not include explanations.')
def unique(pairs):
    obj = {}
    for key,value in pairs:
        if key in obj: raise ValueError('duplicate key')
        obj[key] = value
    return obj

def parse(raw, processed_size, original_size):
    pw,ph = processed_size; ow,oh = original_size
    if any(type(v) is not int or v <= 0 for v in (pw,ph,ow,oh)): raise ValueError('invalid dimensions')
    obj = json.loads(raw, object_pairs_hook=unique)
    if type(obj) is not dict or set(obj) != {'point_2d'}: raise ValueError('schema')
    point = obj['point_2d']
    if type(point) is not list or len(point) != 2: raise ValueError('point shape')
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in point): raise ValueError('nonfinite or nonnumeric')
    x,y = point
    if not (0 <= x < pw and 0 <= y < ph): raise ValueError('out of bounds')
    return {'processed_point':point, 'original_point':[x*ow/pw,y*oh/ph]}

from design import *
from design import spec as template
def spec(ph):
    result=template(ph)
    if ph in ('dev','B9'):
        for z in result['jobs']:
            z['argv'][2]=str(N/'worker9.py')
    return result
def jobfile(ph):
    return J/(ph+('.mm.spec' if ph in ('dev','B9') else '.spec'))

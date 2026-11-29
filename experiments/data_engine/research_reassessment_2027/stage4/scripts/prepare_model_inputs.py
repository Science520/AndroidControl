"""Render target-free validation inputs; never pass audit fields to an inference model."""
import hashlib,json,pathlib,logging
HERE=pathlib.Path(__file__).resolve().parents[1]
logging.basicConfig(level=logging.INFO,format='%(asctime)s %(message)s')
def render(r):
    c=r['context']; order=['goal','history','step_instruction'];labels={'goal':'Goal','history':'Previous actions','step_instruction':'Instruction'}
    if r['transformation_type']=='format_reordered':
        order=r['transformation_parameters']['field_order'];labels=dict(zip(order,r['transformation_parameters']['field_labels']))
    parts=[]
    for f in order:
        v=c[f]
        if v is None:continue
        if f=='history':
            if isinstance(v,list):
                body='\n'.join(f'{i+1}. '+json.dumps(a,ensure_ascii=False,separators=(',',':')) for i,a in enumerate(v)) or 'none'
            else:
                body=v
            parts.append(labels[f]+':\n'+body)
        else:parts.append(labels[f]+': '+v)
    return '\n'.join(parts+['Choose the next action.'])
def main():
    rows=[json.loads(l) for l in (HERE/'data/counterfactual_records.jsonl').read_text().splitlines()]
    mapping={};count=0
    with (HERE/'data/model_inputs_validation.jsonl').open('w') as f:
        for r in rows:
            if r['split']!='validation':continue
            rid=hashlib.sha256(r['record_id'].encode()).hexdigest();mapping[rid]=r['record_id']
            out={'input_id':rid,'screenshot':r['screenshot'],'screenshot_sha256':r['screenshot_sha256'],'user_text':render(r),'availability':r['availability']}
            assert set(out)=={'input_id','screenshot','screenshot_sha256','user_text','availability'}
            f.write(json.dumps(out,ensure_ascii=False)+'\n');count+=1
    (HERE/'audit/model_input_mapping.json').write_text(json.dumps(mapping,indent=2)+'\n')
    logging.info('Prepared %d target-free validation inputs; evaluator mapping stored separately',count)
if __name__=='__main__':main()

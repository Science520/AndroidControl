from inventory import *
import jsonschema
schema=(p/'ontology_v2.json').read_bytes()
validator=jsonschema.Draft202012Validator(json.loads(schema))
pilot=json.loads((p/'pilot.json').read_text())
pred=[]
for i in range(3):
 texts=(p/'blind'/f'inputs{i}.jsonl').read_text().splitlines()
 raws=(p/'blind'/f'raw{i}.jsonl').read_bytes().splitlines()
 assert len(texts)==len(raws)==20
 for j,(text,raw) in enumerate(zip(texts,raws)):
  item=pilot[20*i+j];rid=item['context']['review_id']
  assert text==(p/'instruction.txt').read_text()+'\t'+json.dumps(item['context'],ensure_ascii=False)
  response=json.loads(raw);validator.validate(response)
  assert response['review_id']==rid
  image=sha((root/'data/media/images'/f'stage5_{rid}.png').read_bytes());assert image==item['image']['sha256']
  pred.append(dict(review_id=rid,model='gpt-6-astra',effort='medium',prompt_sha256=sha(text.encode()),schema_sha256=sha(schema),image_sha256=image,raw_sha256=sha(raw),result=response))
dest=p/'gpt_predictions.jsonl'
blob=''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in pred)
if dest.stat().st_size==0:dest.write_text(blob)
assert dest.read_text()==blob
print('validated',len(pred))
assert get('projects/15/')['is_draft'] and get('projects/16/')['task_number']==0
def tasks():
 rows=get('tasks?project=15&page_size=100&fields=all')['tasks']
 assert len(rows)==60 and not any(r['annotations'] for r in rows)
 return {r['data']['review_id']:r for r in rows}
for provider,model in [('gpt','gpt-6-astra'),('claude','claude-opus-5-5')]:
 records=list(map(json.loads,(p/f'{provider}_predictions.jsonl').open()))
 if not records:continue
 actual=tasks()
 assert len(records)==len(set(x['review_id'] for x in records))==60
 for j,x in enumerate(records):
  rid=x['review_id'];t=actual[rid];validator.validate(x['result'])
  assert x['model']==model and x['result']['review_id']==rid
  assert all(x[k]==pred[j][k] for k in ('prompt_sha256','schema_sha256','image_sha256','review_id'))
  version=model+'-medium-'+x['prompt_sha256']
  if any(q['model_version']==version for q in t['predictions']):continue
  result=[dict(from_name='assessment',to_name='screen',type='textarea',value=dict(text=[json.dumps(x,ensure_ascii=False)]))]
  r=s.post(base+'/api/predictions/',json=dict(task=t['id'],model_version=version,result=result),timeout=60)
  if not r.ok:print(r.status_code,r.text[:180])
  r.raise_for_status()
  if j%10==9:print(provider,j+1,flush=True)
 actual=tasks()
 for x in records:
  matches=[q for q in actual[x['review_id']]['predictions'] if q['model_version']==model+'-medium-'+x['prompt_sha256']]
  assert len(matches)==1 and json.loads(matches[0]['result'][0]['value']['text'][0])==x
 print('verified',model,len(records))

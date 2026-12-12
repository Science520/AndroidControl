import subprocess,json,jsonschema,hashlib,base64,tempfile,sys,time
from pathlib import Path
p=Path(__file__).resolve().parent
provider=sys.argv[1]
model={'gpt':'gpt-6-astra','claude':'claude-opus-5-5'}[provider]
schema=(p/'ontology_v2.json').read_text()
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=p/'raw'/provider;raw.mkdir(parents=True,exist_ok=True)
dest=p/(provider+'_predictions.jsonl')
dest.touch(exist_ok=True)
done={json.loads(l)['review_id'] for l in dest.open()}
for item in json.loads((p/'pilot.json').read_text()):
 rid=item['context']['review_id']
 if rid in done:continue
 text=(p/'instruction.txt').read_text()+'\t'+json.dumps(item['context'],ensure_ascii=False)
 png=(p.parents[4]/item['image']['path']).read_bytes()
 assert sha(png)==item['image']['sha256']
 path=raw/(rid+'_'+str(time.time_ns()))
 print(time.ctime(),model,rid,flush=True)
 with tempfile.TemporaryDirectory() as folder:
  if provider=='gpt':
   Path(folder,'image.png').write_bytes(png)
   Path(folder,'schema.json').write_text(schema)
   cmd=['codex','exec','--ignore-user-config','--ephemeral','--skip-git-repo-check','--sandbox','read-only','-m',model,'-c','model_reasoning_effort="medium"','--output-schema','schema.json','--json','-i','image.png','-']
   data=text
  else:
   cmd=['claude','-p','--model',model,'--effort','medium','--safe-mode','--restricted','--tools','','--strict-mcp-config','--no-session-persistence','--input-format','stream-json','--output-format','stream-json','--verbose','--json-schema',schema]
   data=json.dumps(dict(type='user',message=dict(role='user',content=[dict(type='image',source=dict(type='base64',media_type='image/png',data=base64.b64encode(png).decode())),dict(type='text',text=text)])))+'\n'
  with path.open('xb') as stdout,path.with_suffix('.err').open('xb') as stderr:
   subprocess.run(cmd,cwd=folder,input=data.encode(),stdout=stdout,stderr=stderr,check=True,timeout=360)
 events=list(map(json.loads,path.read_text().splitlines()))
 if provider=='gpt':
  assert not any(e.get('item',{}).get('type') in ('command_execution','mcp_tool_call','web_search') for e in events)
  result=json.loads([e['item']['text'] for e in events if e['type']=='item.completed' and e['item']['type']=='agent_message'][-1])
 else:
  assert model in events[-1]['modelUsage']
  result=events[-1]['structured_output']
 jsonschema.validate(result,json.loads(schema));assert result['review_id']==rid
 with dest.open('a') as out: print(json.dumps(dict(review_id=rid,model=model,effort='medium',prompt_sha256=sha(text.encode()),schema_sha256=sha(schema.encode()),image_sha256=sha(png),raw_sha256=sha(path.read_bytes()),result=result)),file=out)

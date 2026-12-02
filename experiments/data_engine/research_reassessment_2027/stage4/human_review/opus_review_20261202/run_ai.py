import base64,datetime,hashlib,json,logging,os,pathlib,subprocess,tempfile,urllib.request,sys
import jsonschema
from concurrent.futures import ThreadPoolExecutor
O=pathlib.Path(__file__).resolve().parent;A=O.parent/'ai_blind_review';MODEL='claude-opus-5-5';CLI='/home/shuhan/.local/bin/claude'
logging.basicConfig(level=logging.INFO,format='%(asctime)s %(message)s')
sha=lambda b:hashlib.sha256(b).hexdigest()
def save(n,v):(O/n).write_text(json.dumps(v,indent=2)+'\n')
def main():
 receipt=json.loads((O/'human_export_receipt.json').read_text());assert sha((O/receipt['file']).read_bytes())==receipt['sha256']
 cred=json.loads(pathlib.Path('/home/shuhan/.claude/.credentials.json').read_text());token=cred['claudeAiOauth']['accessToken']
 req=urllib.request.Request('https://api.anthropic.com/v1/models',headers={'Authorization':'Bearer '+token,'anthropic-version':'2023-06-01','anthropic-beta':'oauth-2025-04-20'})
 catalog=json.load(urllib.request.urlopen(req,timeout=30));assert MODEL in [x['id'] for x in catalog['data']]
 schema=json.loads((A/'response.schema.json').read_text());tasks=json.loads((A/'inputs/tasks.json').read_text())
 instruction=(A/'inputs/reviewer_instruction.txt').read_text()+'\nAll explanations and actions must be in English. Return only the requested structured record.'
 argv=[CLI,'--print','--model',MODEL,'--safe-mode','--restricted','--tools','','--strict-mcp-config','--mcp-config','{"mcpServers":{}}','--no-session-persistence','--no-chrome','--input-format','stream-json','--output-format','stream-json','--verbose','--system-prompt',instruction,'--json-schema',json.dumps(schema)]
 env={k:v for k,v in os.environ.items() if k in ['HOME','PATH','LANG','LC_ALL','TERM','SSL_CERT_FILE','SSL_CERT_DIR','HTTP_PROXY','HTTPS_PROXY','NO_PROXY','http_proxy','https_proxy','no_proxy']}
 save('ai_model_metadata.json',{'model_requested':MODEL,'catalog_verified':True,'cli_version':subprocess.check_output([CLI,'--version'],text=True).strip(),'settings':argv[1:],'fallback':False,'tools':['StructuredOutput (schema output only)'],'input_method':'inline original PNG image through stream-json stdin','started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()})
 (O/'raw').mkdir(exist_ok=True);valid=[];raws=[];invalid=[]
 limit=int(sys.argv[1]) if len(sys.argv)>1 else 24
 def launch(t):
  rid=t['review_id'];path=O/'raw'/(rid+'.jsonl');err=O/'raw'/(rid+'.stderr')
  if path.exists():return
  png=(A/'inputs'/t['screenshot']).read_bytes();assert sha(png)==t['screenshot_sha256']
  context={k:t[k] for k in ['review_id','goal','previous_actions']}
  message={'type':'user','message':{'role':'user','content':[{'type':'image','source':{'type':'base64','media_type':'image/png','data':base64.b64encode(png).decode()}},{'type':'text','text':json.dumps(context,ensure_ascii=False)}]}}
  logging.info('START independent task %s',rid)
  with tempfile.TemporaryDirectory(prefix='stage4-blind-') as work,path.open('x') as out,err.open('x') as stderr:
   proc=subprocess.run(argv,input=json.dumps(message)+'\n',text=True,stdout=out,stderr=stderr,cwd=work,env=env,timeout=900)
  save('raw/'+rid+'.exit.json',{'returncode':proc.returncode})
  logging.info('RESPONSE saved %s (exit %s)',rid,proc.returncode)
 if limit>1:
  with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(launch,tasks[:limit]))
 for i,t in enumerate(tasks[:limit]):
  rid=t['review_id'];png=(A/'inputs'/t['screenshot']).read_bytes();assert sha(png)==t['screenshot_sha256']
  context={k:t[k] for k in ['review_id','goal','previous_actions']}
  message={'type':'user','message':{'role':'user','content':[{'type':'image','source':{'type':'base64','media_type':'image/png','data':base64.b64encode(png).decode()}},{'type':'text','text':json.dumps(context,ensure_ascii=False)}]}}
  path=O/'raw'/(rid+'.jsonl');err=O/'raw'/(rid+'.stderr')
  if not path.exists():
   logging.info('START %d/%d %s',i+1,limit,rid)
   with tempfile.TemporaryDirectory(prefix='stage4-blind-') as work,path.open('x') as out,err.open('x') as stderr:
    proc=subprocess.run(argv,input=json.dumps(message)+'\n',text=True,stdout=out,stderr=stderr,cwd=work,env=env,timeout=900)
   save('raw/'+rid+'.exit.json',{'returncode':proc.returncode})
  events=[json.loads(x) for x in path.read_text().splitlines() if x.strip()];init=next((x for x in events if x.get('type')=='system' and x.get('subtype')=='init'),{})
  result=next((x for x in reversed(events) if x.get('type')=='result'),{})
  raws.append({'review_id':rid,'events':events})
  try:
   assert init.get('model')==MODEL,('runtime model mismatch',init.get('model'))
   assert set(init.get('tools',[])) <= {'StructuredOutput'},('Unexpected tools enabled',init.get('tools'))
   assert not result.get('is_error') and result.get('subtype')=='success',result.get('subtype')
   usage=result.get('modelUsage',{});assert MODEL in usage,('Missing exact model usage metadata',list(usage))
   record=result['structured_output'];jsonschema.validate(record,schema);assert record['review_id']==rid
   valid.append(record);logging.info('VALID %d/%d %s %s',i+1,limit,rid,record['proposed_sufficiency_label'])
  except Exception as e:
   invalid.append({'review_id':rid,'error':str(e)});logging.error('INVALID %s: %s',rid,e)
   if i==0:save('invalid_outputs.json',invalid);break
 (O/'ai_review_raw.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in raws))
 (O/'ai_review_validated.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in valid));save('invalid_outputs.json',invalid)
 save('ai_review_manifest.json',{'status':'complete' if len(valid)==24 else 'partial','model_id':MODEL,'valid_count':len(valid),'invalid_count':len(invalid),'expected_count':24,'human_export_sha256':receipt['sha256'],'input_tasks_sha256':sha((A/'inputs/tasks.json').read_bytes()),'inputs':{t['review_id']:t['screenshot_sha256'] for t in tasks},'output_hashes':{n:sha((O/n).read_bytes()) for n in ['ai_review_raw.jsonl','ai_review_validated.jsonl','ai_model_metadata.json','ai_review_protocol.md']},'sealed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()})
 if len(valid)==24:
  for n in ['ai_review_raw.jsonl','ai_review_validated.jsonl','ai_review_manifest.json','ai_model_metadata.json']:(O/n).chmod(0o400)
 logging.info('CHECKPOINT valid=%d invalid=%d',len(valid),len(invalid))
if __name__=='__main__':main()

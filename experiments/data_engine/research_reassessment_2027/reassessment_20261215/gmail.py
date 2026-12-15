from pathlib import Path as P
import sys,hashlib,gzip,json,re,collections
p=P(__file__).resolve().parent;r=p.parent;root=r.parents[2];s=r/'stage5';ax=s/'accessibility_tree'
sys.path.insert(0,str(ax))
from android_env.proto.a11y.android_accessibility_forest_pb2 import AndroidAccessibilityForest as Forest
from PIL import Image
files={}
def sha(b):return hashlib.sha256(b).hexdigest()
def mark(f):
 with f.open('rb') as a:files[str(f.relative_to(root))]=hashlib.file_digest(a,'sha256').hexdigest()
 return f
def lines(f):return [json.loads(l) for l in mark(f).open()]
for f in (ax/'android_env/proto/a11y').glob('*proto'):mark(f)
key={x['key']:x for x in lines(s/'stage_a_v2/key.jsonl') if x['group']=='T2'}
cases={key[x['key']]['source']:x for x in lines(s/'stage_a_v2/cases.jsonl') if x['variant']=='intact' and x['key'] in key}
sel=[];c=collections.Counter();apps=collections.Counter()
for idx in sorted(ax.glob('*00020.jsonl')):
 with gzip.open(mark(idx.with_suffix('.trees.pb.gz')),'rb') as stream:
  for z in lines(idx):
   raw=stream.read(z['length']);src=f"ac:{z['episode']}:{z['step']}"
   if src not in cases:continue
   row=cases[src];k=key[row['key']];a=k['target'];v=k['value']
   assert sha(raw)==z['tree'] and z['screenshot']==row['screenshot_sha256'] and row['history'][-1]['text'].strip()==v
   im=root/row['screenshot']
   with Image.open(im) as image:x,y=a['x']*image.width,a['y']*image.height
   nodes=[n for w in Forest.FromString(raw).windows for n in w.tree.nodes if n.is_visible_to_user]
   def hit(b):return b.left<=x<b.right and b.top<=y<b.bottom
   send=[n for n in nodes if hit(n.bounds_in_screen) and n.is_clickable and n.is_enabled and re.fullmatch('send(?: (?:message|email|mail))?',(n.content_description or n.text).strip(),re.I)]
   email=bool(re.fullmatch(r'[\w.+-]+@[\w.-]+\.\w+',v))
   shown=any(v.casefold() in (n.text+' '+n.content_description).casefold() for n in nodes)
   c['total']+=1;c['email']+=email;c['send']+=bool(send);c['both']+=bool(send) and email
   if len(send)==1 and email and shown:
    c[tuple(sorted(set(n.view_id_resource_name for n in nodes if v.casefold() in (n.text+' '+n.content_description).casefold())))]+=1
    if send[0].package_name!='com.google.android.gm':continue
    def has(n):return v.casefold() in (n.text+' '+n.content_description).casefold()
    def attr(n):return (n.class_name.split('.')[-1],n.view_id_resource_name.split('/')[-1],n.is_editable,n.is_focused,n.is_selected,n.is_clickable,n.text.casefold()==v.casefold(),n.content_description.casefold()==v.casefold())
    c[tuple(sorted(attr(n) for n in nodes if has(n)))]+=1
    n=send[0];box=n.bounds_in_screen;apps[n.package_name]+=1
    sel.append(dict(id=row['key'],episode=z['episode'],screenshot=row['screenshot'],sha=z['screenshot'],value=v,history=row['history'],target=a,box=[box.left/image.width,box.top/image.height,box.right/image.width,box.bottom/image.height],app=n.package_name,fields=sorted(set(n.view_id_resource_name for n in nodes if v.casefold() in (n.text+' '+n.content_description).casefold()))))
 print(idx.name,len(sel),flush=True)
print(c,apps)
(p/'gmail.json').write_text(json.dumps(sorted(sel,key=lambda x:sha(x['id'].encode()))))
(p/'ax_gmail.json').write_text(json.dumps(files,indent=1))

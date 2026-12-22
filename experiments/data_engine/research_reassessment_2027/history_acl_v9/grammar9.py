"""Open JSON values under the project serializer. No reference list or training vocabulary."""
import functools,json,itertools,regex
from collections import defaultdict
NUM=r'(?:0(?:\.[0-9]+)?|1(?:\.0+)?)'
CHAR=r'(?:[^"\\\x00-\x1f]|\\(?:["\\/bfnrt]|u[0-9A-Fa-f]{4}))'
STRING='"'+CHAR+'*"'
FIELDS=dict(click=dict(x=NUM,y=NUM),long_press=dict(x=NUM,y=NUM),
            scroll=dict(direction=r'"(?:left|right|up|down)"'),type=dict(text=STRING),
            open_app=dict(app_name=STRING),home={},back={},wait={})
@functools.lru_cache(None)
def schema(key):
    choices=[]
    for ty,fields in FIELDS.items():
        for order in itertools.permutations(fields):
            obj=regex.escape('{"'+key+'":"'+ty+'"')
            for k in order:obj+=regex.escape(',"'+k+'":')+fields[k]
            choices.append(obj+r'\}')
    return regex.compile('(?:'+'|'.join(choices)+')')

def canonical(y,key):
    obj={key:y['action'],**{k:y[k] for k in FIELDS[y['action']]}}
    return json.dumps(obj,ensure_ascii=False,separators=(',',':'))

def check(tok,rows):
    n=longest=0
    for y in rows:
        for key in ('action','event'):
            s=canonical(y,key)
            ids=tok.encode(s,add_special_tokens=False)
            assert len(ids)<96 and tok.decode(ids,clean_up_tokenization_spaces=False)==s
            assert schema(key).fullmatch(s)
            longest=max(longest,len(ids))
            n+=1
    return n,longest

# Token bytes from the byte-level tokenizer. Prefixes ending inside UTF-8
# sequences are checked with the incremental decoder, never as replacement text.
class Open:
    def __init__(self,tok):
        from transformers.models.gpt2.tokenization_gpt2 import bytes_to_unicode
        rev={v:k for k,v in bytes_to_unicode().items()}
        self.tokens={}
        self.eos=tok.eos_token_id
        specials=set(tok.all_special_ids)
        self.by=defaultdict(list)
        for s,i in tok.get_vocab().items():
            if i in specials or not s or not all(ch in rev for ch in s):continue
            b=bytes(rev[ch] for ch in s)
            self.tokens[i]=b
            self.by[b[0]].append((i,b))
        self.simple=[i for i,b in self.tokens.items() if b.isascii() and all(z>=32 and z not in (34,92) for z in b)]
    @staticmethod
    def state(data):
        import codecs
        dec=codecs.getincrementaldecoder('utf-8')()
        s=dec.decode(data)
        partial=dec.getstate()[0]
        for name in ('text','app_name'):
            sep=',"'+name+'":"'
            if sep in s:
                prefix,value=s.split(sep,1)
                m=regex.match(CHAR+'*',value)
                s=prefix+sep+value[m.end():]
                break
        return s,partial
    @functools.lru_cache(4096)
    def next(self,key,s,partial):
        r=schema(key)
        if not partial and r.fullmatch(s):return [self.eos]
        ok=[]
        # Partial UTF-8 can only be continued inside a free string.
        free=s.endswith((',"text":"',',"app_name":"'))
        if free and not partial:ok.extend(self.simple)
        for first,items in self.by.items():
            if not partial and first<128 and not r.fullmatch(s+chr(first),partial=True):continue
            if not free and first>=128:continue
            if partial and not 128<=first<=191:continue
            for i,b in items:
                if free and not partial and b.isascii() and all(z>=32 and z not in (34,92) for z in b):continue
                try:
                    import codecs
                    dec=codecs.getincrementaldecoder('utf-8')()
                    more=dec.decode(partial+b)
                except UnicodeError:continue
                if not r.fullmatch(s+more,partial=True):continue
                if dec.getstate()[0] and not r.fullmatch(s+more+'中',partial=True):continue
                ok.append(i)
        if not ok:raise ValueError('dead grammar state')
        return ok
    def mask(self,keys,width):
        def allowed(index,ids):
            suffix=ids[width:].tolist()
            if self.eos in suffix:return [self.eos]
            data=b''.join(self.tokens[t] for t in suffix)
            return self.next(keys[index],*self.state(data))
        return allowed

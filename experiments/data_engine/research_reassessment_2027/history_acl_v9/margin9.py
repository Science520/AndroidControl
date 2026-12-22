"""Count exact token paths for a fixed prefix. Distinct histories require distinct logits."""
from functools import lru_cache
def variants(tok,s):
    @lru_cache(None)
    def paths(i):
        if i==len(s):return 1
        return sum(paths(j) for j in range(i+1,len(s)+1) if tok.token_to_id(s[i:j]) is not None)
    return paths(0)
if __name__=='__main__':
    from corrections9 import Tokenizer,MODEL
    tok=Tokenizer.from_file(str(MODEL/'tokenizer.json'))
    for key in ('x','y','text','direction','app_name','status','confidence','timestamp'):
        print(key,variants(tok,',"'+key+'"'),variants(tok,key))

"""Freeze Q400 prompts without response data."""
from core import *
from render9 import T,render,eval9,rename
from transformers import AutoTokenizer
import csv,io,math

def template(c,frame,h,labels,outcomes):
    assert h in ('R','N','O','NO')
    ref=frame.replace('V4_PLACEHOLDER',render(c,'Haab'))
    for l,item in enumerate(c['history']):
        if item['action'] not in ('click','long_press'):continue
        orig=T.dumps(rename(item,'a'))
        line=(item['action']+' ['+labels[l]+']') if 'N' in h else orig
        if 'O' in h:
            assert outcomes[l]
            line+='\n   Outcome: '+outcomes[l]
        prefix=f'\n{l+1}. '
        key=prefix+orig+'\n'
        assert ref.count(key)==1
        ref=ref.replace(key,prefix+line+'\n')
    return ref

def main():
    tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
    cs=read(Q/'Q2.cases');idx=read(Q/'Q2.index');cov=read(O/'coverage.json')
    assert digest(D/'ax.json')==cov['ax_digest']
    ax=read(D/'ax.json')
    archived={(x['i'],x['cell']):x for x in read(Q/'b.eval') if x['folder']=='Q2' and x['cell'] in ['Q4','Q7']}
    assert len(archived)==800
    def segments(t):
        a,b=t.rsplit('\nPrevious actions:\n',1)
        _,d=b.rsplit('\nChoose the next action.',1)
        assert 'In your answer, replace KEY with "action".' in d
        return a,d
    def visual(ids):return [(j,x) for j,x in enumerate(ids) if x in (151652,151653,151655)]
    saved={};lens=[];sigs=[];overs=[]
    for i,c in enumerate(cs):
        z=idx[i];frame=z['frame']
        assert frame.count('V4_PLACEHOLDER')==1
        hist=c['history'];labels={d['l']:d['label'] for d in ax[str(i)]}
        taps={l for l,a in enumerate(hist) if a['action'] in ['click','long_press']}
        assert taps==labels.keys()
        ok=i in cov['eligible']
        assert ok==bool(taps and all(labels.values()))
        ref=archived[i,'Q4'];fields=dict(i=i,eligible=int(ok),actions=len(hist),taps=len(taps))
        for k in ('Q4','Q7'):
            x=archived[i,k];old=eval9(c,k,frame)
            assert old==tok.decode(x['ids'],clean_up_tokenization_spaces=False) and sha(old)==x['text']
            assert all(x[p]==z[p] for p in ['sha','grid','pixels'])
            assert visual(x['ids'])==visual(ref['ids'])
            fields[k]=len(x['ids'])
        modes=['R','N'] if ok else ['R']
        for h in modes:
            txt=template(c,frame,h,labels,{})
            assert segments(txt)==segments(old)==segments(eval9(c,'Q4',frame))
            assert segments(txt)[0].endswith('Goal: '+c['goal'])
            seq=txt.rsplit('\nPrevious actions:\n',1)[1].rsplit('\nChoose the next action.',1)[0]
            parts=[]
            for l,item in enumerate(hist):
                a=rename(item,'a')
                parts.append(f'{l+1}. '+(a['action']+' ['+labels[l]+']' if h=='N' and l in taps else T.dumps(a)))
            assert seq=='\n'.join(parts)
            if h=='R':
                assert txt==old.replace(',"status":"ok"}','}')
            ids=tok.encode(txt,add_special_tokens=False)
            assert tok.decode(ids,clean_up_tokenization_spaces=False)==txt
            assert visual(ids)==visual(ref['ids']) and ids.count(151655)==math.prod(z['grid'])//4
            if len(ids)+96>2048:overs.append([i,h])
            x=dict(i=i,cell=h,ids=ids,text=sha(txt),**{p:z[p] for p in ('grid','pixels','sha')})
            if ok:saved.setdefault(i,{})[h]=x
            sigs.append([i,h,sha(dump(x))])
            fields[h]=len(ids)
            for base in ['Q4','Q7','R']:fields[h+'_minus_'+base]=len(ids)-fields[base]
        lens.append(fields)
    assert not overs,overs
    f=io.StringIO();w=csv.DictWriter(f,fieldnames=max(lens,key=len).keys(),lineterminator='\n');w.writeheader();w.writerows(lens)
    put(O/'lengths.csv',f.getvalue());put(D/'inputs.json',saved);put(D/'transfer.signatures',sigs)
    put(O/'matching.json',dict(checked=400,matched=len(saved),over_limit=overs,unmatched=0,original_prompts=800,
        inputs=digest(D/'inputs.json'),signatures=digest(D/'transfer.signatures'),limit=2048,reply=96,
        verified=['goal','schema','outside_history','image tokens and positions','grid','screen','pixels','step sequence','unchanged non-taps']))
    log('all prompts and visual tokens matched',len(saved))
if __name__=='__main__':main()

"""Read generated PDF and log, make local inspection thumbnails and check anonymity."""
from pathlib import Path
import fitz,re,json,sys
p=Path(__file__).resolve().parent
d=p/'paper';v=p/'private'
D=fitz.open(d/'main.pdf');log=(d/'main.log').read_text(errors='replace')
lines=[x for x in log.splitlines() if 'Overfull' in x or 'undefined' in x.lower() or 'Missing character' in x]
text='\n'.join(x.get_text() for x in D)
def locate(t):
    return next((x.number+1 for x in D if t in x.get_text()),None)
refs=(d/'main.bbl').read_text()
cites=set(re.findall(r'\\citation\{([^}]+)',(d/'main.aux').read_text()))
keys=set(','.join(cites).split(','));missing=[k for k in keys if '{'+k+'}' not in refs]
body=locate('Conclusion')
info=dict(pages=len(D),content_pages=body,limitations=locate('Limitations'),references=locate('References'),unresolved=missing,citations=len(keys),overfull_or_missing=lines,figures=len(set(re.findall(r'\\newlabel\{fig:([^}]+)',(d/'main.aux').read_text()))),issue_replacement=text.count('\ufffd'),anonymous='Anonymous' in text and not re.search(r'@gmail|/home/|/cpfs|dsw[0-9]|Science520|shuhan|GPU-[a-f0-9]{5}|@[a-zA-Z]+\.edu|github.com/.+AndroidControl',text+str(D.metadata),re.I),embedded=all(doc[1] not in ('n/a','') for page in D for doc in page.get_fonts()))
print(info)
for page in D:
    page.get_pixmap(matrix=fitz.Matrix(1.1,1.1)).save(v/f'paper-{page.number+1}.png')
    t=page.get_text().strip();print(page.number+1,len(t),t.replace('\n',' ')[:55],t.replace('\n',' ')[-42:])
(v/'pdftext.txt').write_text(text)
(p/'paper_check.json').write_text(json.dumps(info,indent=2)+'\n')
if '--strict' in sys.argv:
    assert body and body<=4 and info['limitations']>=body and info['references']>=info['limitations']
    assert not missing and info['anonymous'] and not lines and info['figures']==3 and info['embedded'] and info['issue_replacement']==0

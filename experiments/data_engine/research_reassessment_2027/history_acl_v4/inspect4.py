import fitz,json,re,sys
from pathlib import Path
root=Path(__file__).resolve().parent
f=Path(sys.argv[1])
pdf=fitz.open(f/'main.pdf')
log=(f/'main.log').read_text(errors='replace')
assert 'Overfull' not in log and 'undefined' not in log.lower() and 'Missing character' not in log
assert not pdf.metadata['author'] and not pdf.metadata['title']
t=' '.join(p.get_text() for p in pdf)
for pattern in [r'(?i)shuhan|audrey|cpfs01|science520|history_acl|/home/|@gmail',r'\?\?']:
    assert not re.search(pattern,t)
conclusion=next(p.number+1 for p in pdf if 'Conclusion' in p.get_text())
limits=next(p.number+1 for p in pdf if 'Limitations' in p.get_text())
assert conclusion<=limits<=8
for p in pdf:
    assert all(0<=b[0]<b[2]<=p.rect.width+1 and b[1]>=0 and b[3]<=p.rect.height+1 for b in p.get_text('blocks'))
    p.get_pixmap(matrix=fitz.Matrix(1.05,1.05)).save(root/'private'/('review%d.png'%(p.number+1)))
print(json.dumps(dict(pages=len(pdf),conclusion=conclusion,limitations=limits,overflows=0,missing_glyphs=0,citations='resolved',author_field='blank')))

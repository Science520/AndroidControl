"""Read the complete review source, render a Markdown copy and link synthetic figures."""
from pathlib import Path
import re,subprocess,fitz
p=Path(__file__).resolve().parent/'paper'
main=(p/'main.tex').read_text()
title=re.search(r'\\title\{(.*)\}',(p/'setup.tex').read_text()).group(1)
abstract=main.split(r'\begin{abstract}')[1].split(r'\end{abstract}')[0].strip().replace(r'\%', '%')
abstract=re.sub(r'\\texttt\{(\w+)\}',r'`\1`',abstract)
text=subprocess.check_output(['pandoc','-f','latex','-t','gfm+tex_math_dollars','--wrap=none','--bibliography=references.bib','--citeproc','--metadata=reference-section-title:References','main.tex'],cwd=p,text=True)
def fig(m):
    fn=m.group(1)
    with fitz.open(p/(fn+'.pdf')) as doc:doc[0].get_pixmap(matrix=fitz.Matrix(3,3)).save(p/(fn+'.png'))
    alt=re.sub('<[^>]+>','',m.group(2))
    return f'![{alt}]({fn}.png)\n\n*{alt}*'
text=re.sub(r'<figure .*?>\n<embed src="(.*?).pdf" />\n<figcaption>(.*?)</figcaption>\n</figure>',fig,text)
text=re.sub(r'<a href="#[^>]+>(\d+)</a>',r'\1',text)
text=re.sub(r'^# ', '## ',text,flags=re.M)
text=text.replace('$`','$').replace('`$','$')
assert text.count('](intervention.png)')==1 and '](benefits.png)' in text and '](flows.png)' in text
(p/'draft.md').write_text('# '+title+'\n\nAnonymous ACL submission\n\n## Abstract\n\n'+abstract+'\n\n'+text)
print('Markdown words',len(text.split()))

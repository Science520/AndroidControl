"""Signal the existing owner after a completed local writing review. Never launches a lease."""
from protocol3 import *
from driver import check_health
s=read(P/'status.json')
assert s['state']=='REVIEW_READY' and s['charged_sequences']==s['rows_done']==42440
assert s['cleanup_verified'] and not s['active_leases'] and check_health()==(True,0)
assert (P/'research_end.json').exists() and not (P/'STOP_AFTER_PHASE').exists()
files=['paper/main.tex','paper/main.pdf','paper/references.bib','paper/draft.md','paper/benefits.pdf','paper/intervention.pdf','paper/flows.pdf','paper_check.json','README.md','REVIEW.md','REPORT.md','AI_USE.md','ACCESS.md','READINESS.md','RESPONSIBLE_NLP.md','LEDGER.csv','finalize.py','ledger.py','costs.py','costs.csv','package.py','verdict.json','matched.csv','M_review.json']
for f in files:assert (F/f).stat().st_size>30
put(P/'writing.json',{f:digest(F/f) for f in files},True)

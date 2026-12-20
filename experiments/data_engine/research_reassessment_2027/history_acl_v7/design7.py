"""Frozen cell names are log form, log key, answer key and rendering."""
ARMS=('complete','type','mixed')
EXTRA=['X'+h+o+'b' for o in 'ae' for h in 'ake']
MISSING=['Teab','Tekb']
BRIDGE=MISSING+['Tkeb','Teeb','Tkab']
CORE=[z+h+'e'+f for z in 'HT' for f in 'bp' for h in 'ek']+[z+h+'ab' for z in 'HT' for h in 'ak']
X=['X'+h+o+'b' for o in 'ae' for h in (o,'k')]
REMIND=['T'+h+'e'+f for f in 'rq' for h in 'ek']
SUITES=dict(extra=('R',EXTRA),missing=('N',MISSING),bridge=('N',BRIDGE),
            standard=('R',CORE+X),baseline=('R',CORE+X+REMIND))

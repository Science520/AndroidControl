"""Update the pilot paragraph promptly after clean online closure, without touching scheduling."""
from publish import *
import time
def main():
    q=W/'private'
    while not (A/'dual.exit').exists():
        assert not (q/'driver.exit').exists() and time.time()<int((q/'start').read_text())+6*3600
        time.sleep(15)
    assert int((A/'dual.exit').read_text())==0
    meta=read(A/'holder-after-5102.json')
    assert meta['supervisor_unchanged'] and meta['no_remaining_leases'] and meta['one_context_per_gpu']
    paragraph=online()
    (P/'online.tex').write_text(paragraph)
    build()
    print(paragraph)
if __name__=='__main__':main()

from pathlib import Path
import sys,gzip
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import trial
from replay import replay
# The systematic sample alone may include few successes. Select 32 wins too.
for src in ('formal/a','formal/b'):
    rows=gzip.open(src+'.txt.gz','rb').readlines()
    wins=[r for i,r in enumerate(rows) if i%256 and r.split()[1]==b'15'][:32]
    assert len(wins)==32
    f=Path('work/wins.txt');f.write_bytes(b''.join(wins))
    replay(f)

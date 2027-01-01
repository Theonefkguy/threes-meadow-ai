"""Build diagnostics with the release script's profile-guided compilation."""
import subprocess as sp,shutil
from pathlib import Path
def build(w,tag):
    for f in ['danger.dat','finish.dat','climb.dat','bridge.dat','model.dat','policy.dat','branch.dat','pgo.sh']:
        shutil.copy2(f,w/f)
    flags=next(line.split() for line in Path('release.sh').read_text().splitlines() if line.startswith('./pgo.sh '))
    r=sp.run(flags,cwd=w,check=True,capture_output=True,text=True)
    shutil.copy2(w/'bin/opt',Path('bin')/tag)

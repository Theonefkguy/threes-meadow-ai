"""Recompile frozen code with matching profile generation, re-decide 128 games."""
from pathlib import Path
import sys,gzip,subprocess as sp,shutil
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import trial
from results import read,store,sha
src=Path('work/clean');src.mkdir(exist_ok=True)
formal=Path('formal')
trial.verify_freeze(formal)
frozen=read(formal/'freeze.json')
for f in frozen['sources']:shutil.copy2(f,src/f)
sp.run(['./release.sh'],check=True,cwd=src)
exe=src/'bin/opt'
expected=frozen['binary']
assert sha(exe)==expected
result={'binary':expected,'panels':{}}
for p in 'ab':
    rows=gzip.open(formal/(p+'.txt.gz'),'rb').readlines()[::16]
    (src/'selected').write_bytes(b''.join(x.split()[0]+b'\n' for x in rows))
    sp.run(['bin/opt',str(len(rows)),'0',*trial.args],check=True,env=trial.clean(STARTS='selected',LOG='new.txt'),stdout=sp.PIPE,cwd=src)
    assert (src/'new.txt').read_bytes()==b''.join(rows)
    result['panels'][p]=dict(n=len(rows),steps=sum(len(x.split()[-1]) for x in rows),wins=sum(x.split()[1]==b'15' for x in rows),digest=sha(src/'new.txt'))
if Path('reproduction.json').exists():assert read('reproduction.json')==result
else:store('reproduction.json',result)
print(result)

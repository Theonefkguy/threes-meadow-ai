"""Rebuild the five adjustments and all selected geometry tables in a separate directory."""
from pathlib import Path
import os,sys,subprocess as sp,shutil
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from benchmark import read,sha,saved,env
from expanded import patch,path,primary
root=Path('work/rebuild')
root.mkdir(exist_ok=True)
out=root/'work';out.mkdir(exist_ok=True)
(root/'bin').mkdir(exist_ok=True)
for name in ('learn.sh','patches.sh','mix.py','results.py','replay.py','combine.py','expanded.py','stages.py','learn.cpp','patches.cpp','parent.json','release.sh','pgo.sh','main.cpp','audit.cpp'):
    p=Path(name)
    if p.exists():shutil.copy2(p,root/p.name)
for p in [*Path('.').glob('*.h'),*Path('.').glob('*.dat')]:shutil.copy2(p,root/p.name)
assert sha('work/training.txt')==read('inputs.json')['training']['raw']
shutil.copy2('work/training.txt',out/'training.txt')
(root/'experiments').mkdir(exist_ok=True)
e=env(PYTHONPATH=str(Path('../../benchmarks/meadow-bench').resolve()))
def execute(cmd):
    sp.run(cmd,check=True,cwd=root,stdout=sp.DEVNULL,env=e)
spec=read('selection.json')
stages=['learn.sh']
if any(n!='flat' for n in spec['zones']):stages+=['patches.sh']
for script in stages:
    p=root/script
    p.write_text(p.read_text().replace('python3 -B prepare.py','test -f work/training.txt'))
    execute(['./'+script])
execute([sys.executable,'-B','combine.py'])
assert read(root/'experiments/mixtures.json')==read('experiments/mixtures.json')
for i,name in enumerate(spec['parts']):
    assert sha(root/path(i,name))==sha(f'part-{i}.dat')
    assert sha(out/f'fit-{i}.log')==sha(f'experiments/fit-{i}.log')
for i,name in enumerate(spec['zones'],1):
    if name!='flat':
        execute([sys.executable,'-B','-c',f'from expanded import create;create({i},{name!r})'])
        assert sha(root/patch(i,name))==sha(f'zone-{i}.dat')
        assert sha(out/f'patches-{i}.log')==sha(f'experiments/patches-{i}.log')
    else:assert Path(f'zone-{i}.dat').stat().st_size==0
execute(['./release.sh'])
assert sha(root/'bin/opt')==spec['program']
print('selected adjustments and executable exactly reproduced')

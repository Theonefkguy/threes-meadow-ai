"""Reproduce the offline correction in an isolated directory and compare every byte."""
from pathlib import Path
import os,sys,shutil,subprocess as sp
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import trial
from results import sha,read,store
w=Path('work/training-copy')
w.mkdir(exist_ok=True)
(w/'bin').mkdir(exist_ok=True)
(w/'work').mkdir(exist_ok=True)
for p in list(Path('.').glob('*.h'))+[Path(f) for f in ('learn.cpp','mix.py','results.py','replay.py','climb.dat','danger.dat')]:
    shutil.copy2(p,w/p.name)
assert sha('work/train.txt')==read('inputs.json')['train']['combined']
compile=next(l for l in Path('learn.sh').read_text().splitlines() if l.startswith('clang++'))
sp.run(compile.split(),cwd=w,check=True)
with open('work/train.txt','rb') as f:raw=sp.check_output(['bin/learn'],stdin=f,cwd=w)
assert raw==Path('experiments/holdout.log').read_bytes()
sp.run([sys.executable,'-B','mix.py'],cwd=w,check=True,stdout=sp.DEVNULL,env=dict(os.environ,PYTHONPATH=str(Path('../../benchmarks/meadow-bench').resolve())))
s=read('selection.json')
v=dict(inputs=sha('inputs.json'),name=s['name'],deployed=sha('bridge.dat'),residuals=[sha(w/'work'/('residual-'+str(i)+'.dat')) for i in range(4)],metrics=sha('experiments/holdout.log'),base=sha('climb.dat'),epochs=[1,3,1,2],counts=raw.decode().splitlines()[0])
assert sha(w/'work'/(s['name']+'.dat'))==v['deployed']==s['deployed']
file=Path('training.json')
if file.exists():assert read(file)==v
else:store(file,v)
print('training reproduced',v['name'],v['deployed'])

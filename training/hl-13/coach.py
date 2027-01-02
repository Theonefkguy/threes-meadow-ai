from pathlib import Path
import re,subprocess as sp
from concurrent.futures import ThreadPoolExecutor
from results import sha,read,store
from prepare import prepare
def fit(i):
    with open('work/train.txt','rb') as inp,open(f'experiments/fit-{i}.log','w') as log:
        sp.run(['bin/coach',str(i),'0',*read('parent.json')['args']],stdin=inp,stdout=log,check=True)
    return {str(k):sha(f'work/delta-{i}-{k}.dat') for k in range(4)}
if __name__=='__main__':
    prepare()
    flags=re.findall(r'-D[\w=]+',Path('release.sh').read_text()+Path('pgo.sh').read_text())
    sp.run(['clang++','-std=c++20','-O3','-mcpu=native','-ffp-contract=fast','-fno-math-errno','-fno-trapping-math','-fno-exceptions','-fno-rtti',*flags,'-DCOACH','main.cpp','-o','bin/coach'],check=True)
    with ThreadPoolExecutor(4) as pool:manifest={str(i):r for i,r in enumerate(pool.map(fit,range(1,5)),1)}
    if Path('training.json').exists():assert read('training.json')==manifest
    else:store('training.json',manifest)
    print('checked',len(manifest)*4,'corrections')

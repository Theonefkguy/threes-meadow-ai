#!/bin/zsh
set -eu
cd "$(dirname "$0")"
mkdir -p bin work
python3 -B prepare.py
clang++ -std=c++20 -O3 -mcpu=native -DQUICK -DSTAGED -DLEARNED -DROUTE -DRISK -DPAIR -DPHASE -DPIVOT -DREOPEN -DMAPS=0 -DPAIRLIST -DBATCH -DPACKMASK learn.cpp -o bin/learn
python3 -B - <<'PY'
from concurrent.futures import ThreadPoolExecutor
import subprocess as sp
def fit(i):
    with open('work/training.txt','rb') as f,open('work/fit-'+str(i)+'.log','w') as g:
        sp.run(['bin/learn',str(i)],stdin=f,stdout=g,check=True)
with ThreadPoolExecutor(5) as pool:list(pool.map(fit, range(5)))
for i in range(5):
    r=open('work/fit-'+str(i)+'.log').read().splitlines()
    print(i,r[0],r[-1])
PY

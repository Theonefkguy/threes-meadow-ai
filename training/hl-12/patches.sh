#!/bin/zsh
set -eu
cd "$(dirname "$0")"
mkdir -p bin work
test -f work/training.txt
clang++ -std=c++20 -O3 -mcpu=native -DQUICK -DSTAGED -DLEARNED -DROUTE -DRISK -DPAIR -DPHASE -DPIVOT -DREOPEN -DMAPS=0 -DPAIRLIST -DBATCH -DPACKMASK patches.cpp -o bin/patches
python3 -B - <<'PY'
from concurrent.futures import ThreadPoolExecutor
import subprocess as sp
def fit(i):
    with open('work/training.txt','rb') as f,open('work/patches-'+str(i)+'.log','w') as g:
        sp.run(['bin/patches',str(i)],stdin=f,stdout=g,check=True)
with ThreadPoolExecutor(3) as pool:list(pool.map(fit, range(1,5)))
for i in range(1,5):
    r=open('work/patches-'+str(i)+'.log').read().splitlines()
    print(i,r[0],r[-1])
PY

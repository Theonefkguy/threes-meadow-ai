#!/bin/zsh
set -eu
cd "$(dirname "$0")"
mkdir -p bin work
python3 -B data.py
clang++ -std=c++20 -O3 -mcpu=native -DQUICK -DSTAGED -DLEARNED -DROUTE -DRISK -DPAIR -DPHASE -DPIVOT -DREOPEN -DMAPS=0 -DPAIRLIST -DBATCH -DPACKMASK learn.cpp -o bin/learn
bin/learn <work/train.txt >work/learn.log
cat work/learn.log

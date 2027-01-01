#!/bin/zsh
set -eu
cd "$(dirname "$0")"
unset CLIMB FINISH MODEL PARAM SURV STRONG EXTRA LOG STARTS CLOCKS || true
./pgo.sh model.dat -DRISK -DPAIR -DPHASE -DPIVOT -DREOPEN -DMAPS=0 -DMEMO=16 -DOUTER=14 -DTRIPLE=13 -DQUAD=11 -DPAIRLIST -DBATCH -DPACKMASK
clang++ -std=c++20 -mcpu=native -O3 audit.cpp -o bin/audit

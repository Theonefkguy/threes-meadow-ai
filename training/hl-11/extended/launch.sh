#!/bin/zsh
set -eu
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
mkdir -p work/full
python3 -Bu extended/dispatch.py >>work/full/parallel.log
./extended/finish.sh

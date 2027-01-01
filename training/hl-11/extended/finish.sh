#!/bin/zsh
set -eu
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
mkdir -p work/full
python3 -Bu extended/parallel.py >work/full/validation.log
python3 -Bu extended/analysis.py >work/full/analysis.log
cat work/full/validation.log work/full/analysis.log

#!/bin/zsh
set -eu
cd "$(dirname "$0")/.."
mkdir -p work
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
if [[ ! -f formal/verified.json ]]; then python3 -Bu benchmark.py >>work/benchmark.log; fi
python3 -B checks/analysis.py >work/report.log
cat work/report.log

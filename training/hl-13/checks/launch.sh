#!/bin/zsh
set -eu
cd "$(dirname "$0")/.."
mkdir -p work
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
if [[ ! -f selection.json ]]; then python3 -Bu choose.py >>work/choose.log 2>&1; fi
if [[ ! -f formal/verified.json ]]; then
    python3 -Bu benchmark.py >>work/benchmark.log 2>&1
else
    python3 -Bu benchmark.py --verify >>work/benchmark.log 2>&1
fi
python3 -B checks/analysis.py >work/report.log 2>&1
python3 -B checks/validate.py >>work/report.log 2>&1
cat work/report.log

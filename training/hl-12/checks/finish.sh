#!/bin/zsh
set -eu
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
if [[ ! -e formal/usage.json ]]; then python3 -B checks/usage.py >work/usage.log; fi
python3 -B checks/validate.py

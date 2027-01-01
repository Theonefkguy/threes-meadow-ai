#!/bin/zsh
set -eu
cd "$(dirname "$0")/.."
mkdir -p work bin
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
unset CLIMB BRIDGE MODEL PARAM FINISH EXTRA CLOCKS STARTS LOG ARRIVALS LLVM_PROFILE_FILE || true
if [[ ! -e formal/verified.json ]]; then
  python3 -Bu trial.py formal >work/trial.log
fi
python3 -B trial.py formal --verify >work/verify.log
python3 -B checks/stages.py >work/stages.log
python3 -B checks/supplement.py >work/supplement.log
if [[ ! -e reproduction.json ]]; then python3 -B checks/clean-build.py >work/clean.log; fi
if [[ ! -e usage.json ]]; then python3 -B checks/usage.py >work/usage.log; fi
python3 -Bu checks/control.py >work/control.log
python3 -B checks/validation.py
python3 -B checks/report.py

#!/bin/zsh
set -eu
mkdir -p work bin
unset ARRIVALS BRIDGE || true
opts=()
if (( $# >= 2 )); then opts=("${@:2}"); fi
f=($opts -DQUICK -DSTAGED -DLEARNED -DROUTE -std=c++20 -mcpu=native -O3 -ffp-contract=fast -fno-math-errno -fno-trapping-math -fno-exceptions -fno-rtti)
clang++ $f -fprofile-instr-generate main.cpp -o bin/instrument
LLVM_PROFILE_FILE=work/profile.raw MODEL=$1 bin/instrument 8 123500058 3 4 5 525 120 12 120 160 180 108 58 15 8 4 -1900 5 30 0.08736000000000001 0.019656 2.15 72 40 15 9 11 12 0.8 1.7 4 3 60 30 10 380 4320 5310 1.6 0.68 3 4940 0.56 28 160 7780 9400 3 4 1.8 1.1 0.68 -1655 182 6144 10250 4 0.48 83 46 185 714 10752 0.37 90 48 12 3 0.78 1 -1640 10752 2 30 0 0 -70 -25 .78 -635 9000 10752 19 16 20 20000 14 20000 1 14 20000 1 8 1 >work/profile.log
xcrun llvm-profdata merge -o work/profile.bin work/profile.raw
clang++ $f -fprofile-instr-use=work/profile.bin main.cpp -o bin/opt

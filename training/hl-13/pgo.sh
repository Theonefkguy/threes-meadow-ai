#!/bin/zsh
set -eu
mkdir -p work bin
unset PATCH1 PATCH2 PATCH3 PATCH4 PART0 PART1 PART2 PART3 PART4 ARRIVALS BRIDGE || true
opts=()
if (( $# >= 2 )); then opts=("${@:2}"); fi
f=($opts -DQUICK -DSTAGED -DLEARNED -DROUTE -std=c++20 -mcpu=native -O3 -ffp-contract=fast -fno-math-errno -fno-trapping-math -fno-exceptions -fno-rtti)
clang++ $f -fprofile-instr-generate main.cpp -o bin/instrument
LLVM_PROFILE_FILE=work/profile.raw MODEL=$1 bin/instrument 12 133500058 3 4 5 525 120 12 120 160 180 108 58 15 8 4 -1900 5 30 0.079 0.0165 2.15 76 42 12 9 11 12 0.8 1.7 4 3 60 30 10 380 4320 5310 1.6 0.68 3 4940 0.56 28 160 7780 9400 3 4 1.8 1.1 0.68 -1655 182 6144 9350 4 0.51 83 46 185 712 10350 0.3 102 55 11 3 0.78 1 -1750 10752 1 28 0 0 -70 -25 .78 -635 9000 8650 16 15 19 3750 10 20000 1 14 20000 1 8 0 >work/profile.log
xcrun llvm-profdata merge -o work/profile.bin work/profile.raw
clang++ $f -fprofile-instr-use=work/profile.bin main.cpp -o bin/opt

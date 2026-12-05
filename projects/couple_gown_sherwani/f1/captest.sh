#!/usr/bin/env bash
# F1: cap_fill mode test, gate WITHOUT slicing (no Orca).  usage: captest.sh ARM MODE
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/couple_gown_sherwani
A=$1; M=$2; D=$J/f1/captest/${A}_$M; OUT=$J/f1/captest/out_${A}_$M
rm -rf $D $OUT; mkdir -p $D $OUT
cp $J/f1/xfer_$A/parts130/*.npz $D/
$PY scripts/f1/cap_fill.py $D --mode $M
$PY scripts/fig.py export $J/JOB.yaml $OUT $D/bride.npz $D/groom.npz --tilt -45 --no-gate > $OUT/export.log 2>&1
$PY scripts/fig.py gate $J/JOB.yaml $OUT/couple_gown_sherwani-bride-U1.3mf $OUT/couple_gown_sherwani-groom-U1.3mf \
    --npz $D/bride.npz $D/groom.npz --jobs 2 > $OUT/gate.log 2>&1
grep -E "^(PASS|FAIL)  [a-z]|GATE" $OUT/gate.log | cut -c1-200
for w in bride groom; do $PY $J/f1/leaks.py $OUT/couple_gown_sherwani-$w-U1_autocheck.json $J/declared.json $w; done

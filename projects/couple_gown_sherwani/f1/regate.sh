#!/usr/bin/env bash
# F1: re-export + gate a parts130 dir.  usage: regate.sh PARTS130_DIR OUT_DIR TAG
set -uo pipefail
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/couple_gown_sherwani
P=$1; OUT=$2; TAG=$3
t0=$(date +%s)
$PY scripts/fig.py export $J/JOB.yaml $OUT $P/bride.npz $P/groom.npz --tilt -45 --no-gate > $OUT.export.log 2>&1
$PY scripts/f1/waitfor.py --orca --ram 3
t1=$(date +%s)
$PY scripts/fig.py gate $J/JOB.yaml $OUT/couple_gown_sherwani-bride-U1.3mf $OUT/couple_gown_sherwani-groom-U1.3mf \
    --npz $P/bride.npz $P/groom.npz --slice --jobs 2 > $OUT/gate_$TAG.log 2>&1
t2=$(date +%s)
$PY scripts/verify_3mf.py $OUT/couple_gown_sherwani-bride-U1.3mf $OUT/couple_gown_sherwani-groom-U1.3mf > $OUT/verify.log 2>&1
echo "export $((t1-t0)) s, gate $((t2-t1)) s"
grep -E "^(PASS|FAIL)  [a-z]|GATE" $OUT/gate_$TAG.log | cut -c1-230
tail -4 $OUT/verify.log

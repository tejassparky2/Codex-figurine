#!/usr/bin/env bash
# export + gate + verify a claude_parts output dir, like f1/run_fast.sh (tilt -45). usage: bash work/export_gate.sh out/t7
set -u
cd "$(dirname "$0")/../../../../.."           # repo root
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/couple_gown_sherwani; P=$J/f1/claude_parts/$1; OUT=$P/export
mkdir -p $OUT
$PY scripts/f1/waitfor.py --ram 3
$PY scripts/fig.py export $J/JOB.yaml $OUT $P/bride.npz $P/groom.npz --tilt -45 --no-gate > $OUT/export.log 2>&1; tail -5 $OUT/export.log
$PY scripts/f1/waitfor.py --orca --ram 3
$PY scripts/fig.py gate $J/JOB.yaml $OUT/couple_gown_sherwani-bride-U1.3mf $OUT/couple_gown_sherwani-groom-U1.3mf \
    --npz $P/bride.npz $P/groom.npz --slice --jobs 2 > $OUT/gate.log 2>&1 || true
tail -14 $OUT/gate.log
$PY scripts/verify_3mf.py $OUT/couple_gown_sherwani-bride-U1.3mf $OUT/couple_gown_sherwani-groom-U1.3mf > $OUT/verify.log 2>&1 || true
tail -8 $OUT/verify.log
echo "EXPORT_GATE_DONE"

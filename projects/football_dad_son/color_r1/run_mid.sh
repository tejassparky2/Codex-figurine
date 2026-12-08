#!/usr/bin/env bash
# color_r1 middle (final order, 2026-12-08): s5b ball (radial shell) -> colour_cleanup -> s8 csmooth (hairlines,
# goatee) -> s3c mouth cavity -> work/clean.npz.  Then run_tail.sh compact and final_chain.sh.
# (s3_faces.py ft.npz faces.npz and s5_body.py faces.npz body.npz come before; outputs unchanged since the review.)
set -euo pipefail
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; C=projects/football_dad_son/color_r1; W=$C/work
rm -f $W/clean_raw.npz $W/clean_pre_cs.npz
"$PY" $C/s5b_ball.py $W/body.npz $W/body_b.npz > /dev/null
"$PY" -c "import numpy as np; z=np.load('$W/body_b.npz'); np.save('$W/body_person.npy', z['person'])"
"$PY" scripts/colour_cleanup.py $W/body_b.npz $W/clean_raw.npz --config $W/cleanup.json --person $W/body_person.npy --fast-smooth | grep -E "^wrote"
"$PY" $C/s6b_restore.py $W/body_b.npz $W/clean_raw.npz $W/clean_pre_cs.npz
"$PY" $C/s8_csmooth.py $W/clean_pre_cs.npz $W/clean_cs.npz | grep csmooth
"$PY" $C/s3c_mouth.py $W/clean_cs.npz $W/clean_m.npz > /dev/null
cp $W/clean_m.npz $W/clean.npz

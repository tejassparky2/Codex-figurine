#!/usr/bin/env bash
# r7 export -> gate --slice -> verify -> circles (43 r6 + r7 fixtures), timed with scripts/bench.py (run from the repo root)
# SRC = the npz folder (default color_r7/out), LOG = the gate log name in models/parts_r7 (default gate_r7.log)
# JOBS = gate slicing jobs (default 1: the PC crashed twice at full commit memory on 2026-12-05)
set -u
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/couple_gown_sherwani; O=$J/models/parts_r7; T=$J/color_r7/export_gate_times.tsv
SRC=$J/${SRC:-color_r7/out}; LOG=${LOG:-gate_r7.log}; JOBS=${JOBS:-1}
mkdir -p $O
$PY scripts/f1/waitfor.py --ram 3
$PY scripts/bench.py --name export --tsv $T -- $PY scripts/fig.py export $J/JOB.yaml $O $SRC/bride.npz $SRC/groom.npz --tilt -45 --no-gate
$PY scripts/f1/waitfor.py --orca --ram 3
$PY scripts/bench.py --name gate --tsv $T -- $PY scripts/fig.py gate $J/JOB.yaml $O/couple_gown_sherwani-bride-U1.3mf $O/couple_gown_sherwani-groom-U1.3mf --npz $SRC/bride.npz $SRC/groom.npz --slice --jobs $JOBS > $O/$LOG 2>&1
tail -15 $O/$LOG
for p in bride groom; do $PY scripts/bench.py --name verify_$p --tsv $T -- $PY scripts/verify_3mf.py $O/couple_gown_sherwani-$p-U1.3mf > $O/verify_$p.log 2>&1; tail -3 $O/verify_$p.log; done
$PY scripts/bench.py --name circles_all --tsv $T -- $PY scripts/circles.py check $O/couple_gown_sherwani-bride-U1.3mf $O/couple_gown_sherwani-groom-U1.3mf --circles $J/color_r7/circles_all.json --report $O/circles_all_r7.json > $O/circles_all_r7.log 2>&1
tail -3 $O/circles_all_r7.log
cat $T

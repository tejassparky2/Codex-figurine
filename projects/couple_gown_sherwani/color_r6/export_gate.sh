#!/usr/bin/env bash
# r6 export -> gate --slice -> verify, timed with scripts/bench.py (run from the repo root)
set -u
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/couple_gown_sherwani; O=$J/models/parts_r6; T=$J/color_r6/export_gate_times.tsv
$PY scripts/f1/waitfor.py --ram 3
$PY scripts/bench.py --name export --tsv $T -- $PY scripts/fig.py export $J/JOB.yaml $O $J/color_r6/out/bride.npz $J/color_r6/out/groom.npz --tilt -45 --no-gate
$PY scripts/f1/waitfor.py --orca --ram 3
$PY scripts/bench.py --name gate --tsv $T -- $PY scripts/fig.py gate $J/JOB.yaml $O/couple_gown_sherwani-bride-U1.3mf $O/couple_gown_sherwani-groom-U1.3mf --npz $J/color_r6/out/bride.npz $J/color_r6/out/groom.npz --slice --jobs 2 > $O/gate_r6b.log 2>&1
tail -15 $O/gate_r6b.log
for p in bride groom; do $PY scripts/bench.py --name verify_$p --tsv $T -- $PY scripts/verify_3mf.py $O/couple_gown_sherwani-$p-U1.3mf > $O/verify_$p.log 2>&1; tail -3 $O/verify_$p.log; done
cat $T

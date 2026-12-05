#!/usr/bin/env bash
# F1 density arm: the r5u colour design carried onto a decimated mesh (scripts/f1/transfer_cut.py), then the
# normal tail: soles (cut 1.0 mm, as r5u) -> parts -> 130 mm -> fixtures -> export -45 -> gate --slice -> verify.
# usage: bash projects/couple_gown_sherwani/f1/run_xfer.sh d800 [--no-gate]
set -euo pipefail
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/couple_gown_sherwani
A=$1; D=$J/f1/xfer_$A; OUT=$J/models/parts_f1_$A
mkdir -p $D
T=$D/times.tsv; rm -f $T
# every stage through scripts/bench.py (coordinator 2026-12-05): wall_s, cpu_s (+children), others_pct, gpu_pct, exit
step() { local name=$1; shift; $PY scripts/bench.py --name "$name" --tsv $T -- "$@"; }
step wait_ram $PY scripts/f1/waitfor.py --ram 3
step transfer $PY scripts/f1/transfer_cut.py $J/f1/arms/$A.npz $D/whole.npz \
     --src $J/color/parts130_r5u/bride.npz $J/color/parts130_r5u/groom.npz --src-scale 1.1538461538 --src-offset 0 0 1.0
step prep_person $PY -c "
import numpy as np; z=dict(np.load('$D/whole.npz')); z['tparent']=z.pop('parent'); np.savez('$D/whole.npz', **z)"
step soles $PY scripts/fig.py soles $J/JOB.yaml $D/whole.npz $D/soled.npz --cut 1.0
step person_npy $PY -c "
import numpy as np; z=np.load('$D/soled.npz'); np.save('$D/person_soled.npy', z['person'].astype(np.int8))"
step parts $PY scripts/fig.py parts $J/JOB.yaml $D/soled.npz $D/parts150 --person $D/person_soled.npy
step scale $PY scripts/f1/scale_parts.py $D/parts150 $D/parts130 --from 150 --to 130
step capfill $PY scripts/f1/cap_fill.py $D/parts130     # one colour per glue cap (no fan spokes)
# the designed eyes / mouth faces (npz `protect`) that autocheck never flags: carried from the r5u parts
step protect $PY scripts/f1/carry_mask.py $D/parts130 $J/color/parts130_r5u
step fixtures_npz $PY scripts/circles.py check $D/parts130/bride.npz $D/parts130/groom.npz --palette $J/color/palette.json \
     --circles $J/circles.json --report $D/circles_npz.json > $D/circles_npz.txt || true
tail -1 $D/circles_npz.txt
step export $PY scripts/fig.py export $J/JOB.yaml $OUT $D/parts130/bride.npz $D/parts130/groom.npz --tilt -45 --no-gate
if [ "${2:-}" != "--no-gate" ]; then
  step wait_orca $PY scripts/f1/waitfor.py --orca --ram 3
  step gate $PY scripts/fig.py gate $J/JOB.yaml $OUT/couple_gown_sherwani-bride-U1.3mf $OUT/couple_gown_sherwani-groom-U1.3mf \
       --npz $D/parts130/bride.npz $D/parts130/groom.npz --slice --jobs 2 > $OUT/gate_f1_$A.log 2>&1 || true
  tail -12 $OUT/gate_f1_$A.log
  step verify $PY scripts/verify_3mf.py $OUT/couple_gown_sherwani-bride-U1.3mf $OUT/couple_gown_sherwani-groom-U1.3mf > $OUT/verify.log 2>&1 || true
  tail -6 $OUT/verify.log
fi

#!/usr/bin/env bash
# color_r1 tail (F1 order, projects/couple_gown_sherwani/f1/run_fast_combo.sh adapted): per part crease cut (protected
# designs) -> weld_safe -> export (him -45, her -25) -> gate --slice -> verify_3mf.  Every stage timed by bench.py.
# usage: bash projects/couple_green_saree/color_r1/run_tail.sh [TAG]   (from the repo root; parts in color_r1/parts)
set -euo pipefail
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
C=projects/couple_green_saree/color_r1
J=projects/couple_green_saree/JOB.yaml
OUT=projects/couple_green_saree/models/parts_r1
TAG=${1:-r1}
T=$C/times.tsv
step() { local name=$1; shift; local res=(--ram 3); [[ $name == gate* ]] && res=(--ram 3 --orca)
  "$PY" scripts/f1/waitfor.py "${res[@]}"; "$PY" scripts/bench.py --name "$name" --tsv "$T" -- "$@"; }
mkdir -p $C/creased $C/welded $OUT
for p in groom bride; do
  [[ ${SKIP_WELD:-0} == 1 ]] && continue
  "$PY" -c "import numpy as np; z=np.load('$C/parts/$p.npz'); pr=np.load('$C/work/soled.npz')['protect'].astype(bool); s=z['src']; m=np.zeros(len(s),bool); m[s>=0]=pr[s[s>=0]]; np.save('$C/creased/$p.protect.npy', m); print('$p protect', int(m.sum()))"
  rm -f "$C/creased/$p.npz" "$C/welded/$p.npz"
  step "crease_$p" "$PY" scripts/crease_cut.py $C/parts/$p.npz $C/creased/$p.npz --band-mm 0.40 --decided $C/creased/$p.protect.npy
  rm -f "$C/welded/$p.w.npz"
  step "weld_$p" "$PY" scripts/weld_safe.py $C/creased/$p.npz $C/welded/$p.w.npz
  step "micro_$p" "$PY" $C/s7_microedge.py $C/welded/$p.w.npz $C/welded/$p.npz
done
# owner 2026-12-08 (option A): groom turn -75 tilt -45, bride turn -30 tilt -25.  fig.py export has no --turn and its
# own scan picks another turn when turn 0 needs > 2 stops, so the turn is baked into the part first (p' = p @ Rz, the
# tilt_project.py --turn convention); the export then plans at turn 0 of the turned part = the owner's orientation.
mkdir -p $C/turned
"$PY" -c "
import numpy as np
for p, t in (('groom', -75.0), ('bride', -30.0)):
    z = dict(np.load('$C/welded/%s.npz' % p)); c, s = np.cos(np.radians(t)), np.sin(np.radians(t))
    z['v'] = (np.asarray(z['v'], float) @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])).astype(z['v'].dtype)
    np.savez('$C/turned/%s.npz' % p, **z); print(p, 'turned', t)"
step export_groom "$PY" scripts/fig.py export $J $OUT $C/turned/groom.npz --tilt -45 --no-gate --prefix couple_green_saree-$TAG
step export_bride "$PY" scripts/fig.py export $J $OUT $C/turned/bride.npz --tilt -25 --no-gate --prefix couple_green_saree-$TAG
ls -la $OUT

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
  "$PY" -c "import numpy as np; z=np.load('$C/parts/$p.npz'); pr=np.load('$C/work/soled.npz')['protect'].astype(bool); s=z['src']; m=np.zeros(len(s),bool); m[s>=0]=pr[s[s>=0]]; m[(s<0)&(z['l']==1)]=True; np.save('$C/creased/$p.protect.npy', m); print('$p protect', int(m.sum()))"
  rm -f "$C/creased/$p.npz" "$C/welded/$p.npz"
  step "crease_$p" "$PY" scripts/crease_cut.py $C/parts/$p.npz $C/creased/$p.npz --band-mm 0.40 --decided $C/creased/$p.protect.npy
  rm -f "$C/welded/$p.w.npz"
  step "weld_$p" "$PY" scripts/weld_safe.py $C/creased/$p.npz $C/welded/$p.w.npz
  # LESSONS Top-15 #11 / PROVEN_METHODS C10: MICRO 0.0003 + split_pinch + drop_micro_bodies (family 70th tools_ac)
  step "micro_$p" "$PY" $C/s7_microedge.py $C/welded/$p.w.npz $C/welded/$p.npz 3e-4
  "$PY" projects/family_70th_birthday/color/tools_ac/split_pinch.py $C/welded/$p.npz
  "$PY" projects/family_70th_birthday/color/tools_ac/drop_micro_bodies.py $C/welded/$p.npz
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
# r1b: the view-only leaks (borders seen edge-on at folds, hem edges at the silhouette) -> autocheck --fix on the
# turned part (the gate's orientation), heads + designs + fuse fill locked (s8_autofix.py)
mkdir -p $C/fixed
if [[ ${SKIP_AUTOFIX:-0} == 1 ]]; then cp -f $C/turned/groom.npz $C/fixed/groom.npz; cp -f $C/turned/bride.npz $C/fixed/bride.npz
else
  step autofix_groom "$PY" $C/s8_autofix.py $C/turned/groom.npz -75 $C/fixed/groom.npz $C/check_r1b/autofix_groom
  step autofix_bride "$PY" $C/s8_autofix.py $C/turned/bride.npz -30 $C/fixed/bride.npz $C/check_r1b/autofix_bride
  # s8b: merge the speckle autocheck --fix leaves in the mesh (groom 492 -> 35 comps < 0.5 mm2, bride 409 -> 15)
  for p in groom bride; do mv -f $C/fixed/$p.npz $C/fixed/${p}_s8.npz
    step "despeckle_$p" "$PY" $C/s8b_despeckle.py $C/turned/$p.npz $C/fixed/${p}_s8.npz $C/check_r1b/autofix_$p/protect.npy $C/fixed/$p.npz $C/check_r1b/autofix_$p/s8b.json
  done
fi
step export_groom "$PY" scripts/fig.py export $J $OUT $C/fixed/groom.npz --tilt -45 --no-gate --prefix couple_green_saree-$TAG
step export_bride "$PY" scripts/fig.py export $J $OUT $C/fixed/bride.npz --tilt -25 --no-gate --prefix couple_green_saree-$TAG
ls -la $OUT

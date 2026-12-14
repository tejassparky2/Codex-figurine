#!/usr/bin/env bash
# r4: bride = bride_up MINUS the owner-painted groom (carve.py, groom caps recessed 0.04 mm, largest body): exact overlap 4.25 -> 0.08 mm3 (glue_fit PASS). Groom file untouched (owner painted it in Orca 16:17).
# v8 READY refit (owner 2026-12-14 "Glue parts position height all fit perfectly and hidden?"): glue_check found Tripo's
# fused contact crossing itself next to the glue caps (bride up to 1.18 mm inside the groom, 705 verts, median 0.27 mm
# from her cap).  push_out.py alternated (bride, groom, x4) -> overlap <= 0.05 mm both ways; verts moved only next
# to the caps (groom 743 max 0.92 mm, bride 1888 max 1.14 mm), topology unchanged.  Then the same turn / export /
# tilt_project / set_support / verify / check_ready as r1_export.sh + r2_ready.sh, pauses read from the new export.
set -uo pipefail
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/couple_green_saree/JOB.yaml
C=projects/couple_green_saree/color_v8; R=$C/ready; OUTP=projects/couple_green_saree/models/parts_v8
T=projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf; OUT=projects/couple_green_saree/models/print_ready
TP=projects/family_70th_birthday/color/tools_ac/tilt_project.py; SS=projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py
declare -A TURN=([groom]=-75 [bride]=15) TILT=([groom]=-45 [bride]=-15) SRC=([groom]=g_it [bride]=bride_cv1)
declare -A NAME=([groom]=CoupleGreenSaree-Groom-200mm-U1-v8-tilt45-READY.3mf [bride]=CoupleGreenSaree-Bride-200mm-U1-v8-tilt15-FIT-READY.3mf)
for p in bride; do
  $PY -c "
import sys; sys.path.insert(0,'scripts')
import numpy as np; from group_orientation import turn
z=dict(np.load('$R/final/${SRC[$p]}.npz')); V=turn(z['v'], ${TURN[$p]}); V[:,2]-=V[:,2].min(); z['v']=V
np.savez('$R/final/$p.npz', **z); print('$p turned', ${TURN[$p]})" || exit 1
  $PY scripts/fig.py export $J $OUTP $R/final/$p.npz --tilt ${TILT[$p]} --no-gate --prefix couple_green_saree-v8 || exit 1
  M=$OUTP/couple_green_saree-v8-$p-U1.3mf; $PY scripts/verify_3mf.py $M
  PA=$($PY -c "import json; print(' '.join('%.2f:%d'%(z,h) for z,h in json.load(open('$M.placement.json'))['pauses']))"); echo "$p pauses $PA"
  $PY $TP $M $T $R/${p}_tilt.3mf --tilt-x ${TILT[$p]} --pause $PA --infill-density 15% || exit 1
  $PY $SS $R/${p}_tilt.3mf $OUT/${NAME[$p]} || exit 1
  $PY scripts/verify_3mf.py $OUT/${NAME[$p]}
  $PY scripts/check_ready.py $OUT/${NAME[$p]} --expect $PA --out $R/slice_$p
  echo ${p}_DONE
done

$PY scripts/fragile_gate.py $R/final/bride.npz -o $R/fragile_bride_npz
echo BRIDE_FIT_DONE

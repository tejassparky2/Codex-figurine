#!/usr/bin/env bash
# color_r1, the whole chain (F1 stage order of projects/couple_gown_sherwani/f1/run_fast_combo.sh, adapted to this job;
# every stage timed by scripts/bench.py into color_r1/times.tsv).  From the repo root:
#   bash projects/couple_green_saree/color_r1/run_r1.sh [FROM]     FROM = nath|label|whole|face|design|glasses|body|clean|parts|tail
# Stages: s0 nath geometry (manifold union) -> s1 texture labels (graph cut) -> s2 lift + face rules + contour split
#   -> face_trace semi_real (eyes, brows, hairline) -> s3 bindi + sindoor (conforming cuts) -> s4 glasses by thickness
#   -> s4b his eyes (one mirrored almond, mirror-symmetric gaze) + brow pads in his face frame (r1b)
#   -> s5 body designs (stole back, kurta hem, kurta side) -> s5b her back + sides traced on the sculpt (r1b)
#   -> s5c edges: the r1b autocheck leak clusters smoothed on the mesh (smooth_mm zones, frame + designs locked)
#   -> colour_cleanup (specks, protected designs) -> compact_paint
#   -> soles 1.0 -> parts (him | her, person_r1) -> cap_fill -> run_tail.sh (crease cut, weld_safe, turn, export)
set -euo pipefail
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
C=projects/couple_green_saree/color_r1
W=$C/work
J=projects/couple_green_saree/JOB.yaml
T=$C/times.tsv
FROM=${1:-nath}
ORDER=(nath label whole face design glasses body clean parts tail)
go=0
run() { local s=$1; [[ $s == "$FROM" ]] && go=1; [[ $go == 1 ]]; }
step() { local name=$1; shift; "$PY" scripts/f1/waitfor.py --ram 3; "$PY" scripts/bench.py --name "$name" --tsv "$T" -- "$@"; }
if run nath; then step nath "$PY" $C/s0_nath.py $W/base_nath.npz $W/nath.json; fi
if run label; then step label "$PY" $C/s1_label.py; fi
if run whole; then step s2_whole "$PY" $C/s2_whole.py; fi
if run face; then
  step face_trace "$PY" scripts/face_trace.py $W/cs.npz $W/ft.npz --palette "#E6BAA8,#0E0E10,#FFFFFF,#FFCC33,#00B51B,#BB1D11" \
       --names skin,black,white,gold,green,red --style semi_real --person $W/cs_person.npy --person-order groom,bride \
       --rgb $W/nm_rgb.npy --frames $W/frames.json --glasses groom --stages eyes,brows,hairline \
       --report $W/ft_report.json --debug-dir $W/ft_dbg
fi
if run design; then step s3_design "$PY" $C/s3_design.py $W/ft.npz $W/design.npz; fi
if run glasses; then step s4_glasses "$PY" $C/s4_glasses.py $W/design.npz $W/glasses.npz; fi
if run glasses; then step s4b_face "$PY" $C/s4b_groom_face.py $W/glasses.npz $W/glasses_f.npz; fi
if run body; then step s5_body "$PY" $C/s5_body.py $W/glasses_f.npz $W/body5.npz
  step s5b_back "$PY" $C/s5b_back.py $W/body5.npz $W/body.npz --report $C/back/s5b.json
  step s5c_edges "$PY" $C/s5c_edges.py $W/body.npz $W/body_c.npz --report $C/check_r1b/s5c.json; fi
if run clean; then
  "$PY" $C/s6_cleanup_cfg.py $W/cleanup.json
  step cleanup "$PY" scripts/colour_cleanup.py $W/body_c.npz $W/clean.npz --config $W/cleanup.json --person $W/nm_person.npy --fast-smooth
  rm -f "$W/compact.npz" "$W/final_p.npz" "$W/soled.npz"     # the shared tools never overwrite
  step compact "$PY" scripts/compact_paint.py $W/clean.npz $W/compact.npz
  "$PY" -c "
import numpy as np; z=dict(np.load('$W/compact.npz')); z['tparent']=z.pop('parent'); np.savez('$W/final_p.npz', **z)"
  step soles "$PY" scripts/fig.py soles $J $W/final_p.npz $W/soled.npz --cut 1.0 || test -s $W/soled.npz
  # r1b: the nath v2 union and her eye cuts left 24 edges under the 0.1 um slicer weld (bride part FAILED: 14
  # degenerate after weld, clean_part made 1 non-manifold); collapse them on the whole model before the split
  step microedge "$PY" $C/s7_microedge.py $W/soled.npz $W/soled_m.npz 1.5e-4 && mv -f $W/soled_m.npz $W/soled.npz
  "$PY" -c "
import numpy as np; z=np.load('$W/soled.npz'); np.save('$W/person_soled.npy', z['person'].astype(np.int8))
np.savez('$C/final_r1.npz', v=z['v'], f=z['f'], l=z['l'], parent=z['tparent'], person=z['person'], protect=z['protect'])
np.save('$C/protect_r1.npy', z['protect'].astype(bool))"
fi
if run parts; then
  rm -f "$C/parts/groom.npz" "$C/parts/bride.npz"
  step parts "$PY" scripts/fig.py parts $J $W/soled.npz $C/parts --person $W/person_soled.npy --names groom,bride --no-sole-check
  step capfill "$PY" scripts/f1/cap_fill.py $C/parts
  # r1b: his glasses joined + deepened, hidden in BOTH the art front (-y) and his face-on view (glasses/fuse_r1b.py)
  mv -f $C/parts/groom.npz $C/parts/groom_prefuse.npz
  ( export HIDE2=-0.283,0.9589,0 INSET=0.15 GMAX_ARM=5 GMAX_LOW=4 GMAX_UP=4 ARM_MIN=1.5 DMIN=1.6 DEEP=1.0
    step glasses_strong "$PY" $C/glasses/fuse_r1b.py $C/parts/groom_prefuse.npz $C/parts/groom.npz 1 --fwd 0 -1 0          --frame groom --dz -1.0 --png $C/glasses/attach.png --report $C/glasses/fuse.json )
fi
if run tail; then bash $C/run_tail.sh r1; fi

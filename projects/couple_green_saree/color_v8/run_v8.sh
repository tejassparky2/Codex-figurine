#!/usr/bin/env bash
# color_v8 chain (T7: one chain script, numbers at the top of each step script).  From the repo root:
#   bash projects/couple_green_saree/color_v8/run_v8.sh [FROM]   FROM = ring|nath|label|whole|face|design|clean|ear|pearl|gbrow|backleg|parts
# ring: n1 ring faces -> n2 remove + fair | nath: n3 designed nath (manifold union) | label: s1 graph cut (texture)
# whole: s2 lift + mouth rules + contour split | face: face_trace semi_real (eyes, brows, hairline)
# design: s3 bindi + sindoor, s4 glasses by thickness | clean: s6 cfg + colour_cleanup | ear: e1 earrings all gold
# pearl: n4 white pearl if it costs no stop | gbrow: g1 his viewer-left brow = mirror of the designed one + slivers | backleg: x1 texture skin on her lower back -> saree | parts: compact_paint, soles 1.0, micro edges, fig.py parts, cap_fill
set -euo pipefail
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
C=projects/couple_green_saree/color_v8; W=$C/work; J=projects/couple_green_saree/JOB.yaml
FROM=${1:-ring}; go=0
run() { [[ $1 == "$FROM" ]] && go=1; [[ $go == 1 ]]; }
wf() { "$PY" scripts/f1/waitfor.py --ram 3 > /dev/null; }
if run ring; then wf; "$PY" $C/n1_ring.py; "$PY" $C/n2_remove.py --render; fi
if run nath; then wf; "$PY" $C/n3_nath.py --render; fi
if run label; then wf; "$PY" $C/s1_label.py; fi
if run whole; then wf; "$PY" $C/s2_whole.py; fi
if run face; then wf; "$PY" scripts/face_trace.py $W/cs.npz $W/ft.npz --palette "#E6BAA8,#0E0E10,#FFFFFF,#FFCC33,#00B51B,#BB1D11" \
  --names skin,black,white,gold,green,red --style semi_real --person $W/cs_person.npy --person-order groom,bride \
  --rgb $W/nm_rgb.npy --frames $W/frames.json --glasses groom --stages eyes,brows,hairline --overrides $C/ft_overrides.json --report $W/ft_report.json --debug-dir $W/ft_dbg; fi
if run design; then "$PY" $C/s3_design.py $W/ft.npz $W/design.npz; "$PY" $C/s4_glasses.py $W/design.npz $W/glasses.npz; fi
if run clean; then "$PY" $C/s6_cleanup_cfg.py $W/cleanup.json
  "$PY" -c "import numpy as np; z=np.load('$W/glasses.npz'); np.save('$W/gl_person.npy', z['person'].astype(np.int8))"
  wf; "$PY" scripts/colour_cleanup.py $W/glasses.npz $W/clean.npz --config $W/cleanup.json --person $W/gl_person.npy --fast-smooth; fi
if run ear; then "$PY" $C/e1_earrings.py $W/clean.npz $W/ear.npz; fi
# brows: face_trace arcs are KEPT (closer to the art); the whole-pad tracer b1_brows.py is the tested alternative
#   (renders/b1_bride_*: thicker blobby pads, fork at the inner end) -> run by hand: b1_brows.py ear.npz brows.npz
if run pearl; then "$PY" $C/n4_pearl.py $W/ear.npz $W/pearl.npz; fi
if run gbrow; then "$PY" $C/g1_brow_mirror.py $W/pearl.npz $W/g1out.npz; fi
if run backleg; then "$PY" $C/x1_backleg.py $W/g1out.npz $W/final.npz; fi
if run parts; then rm -f $W/compact.npz $W/final_p.npz $W/soled.npz
  wf; "$PY" scripts/compact_paint.py $W/final.npz $W/compact.npz
  "$PY" -c "import numpy as np; z=dict(np.load('$W/compact.npz')); z['tparent']=z.pop('parent'); np.savez('$W/final_p.npz', **z)"
  "$PY" scripts/fig.py soles $J $W/final_p.npz $W/soled.npz --cut 1.0 || test -s $W/soled.npz
  "$PY" $C/s7_microedge.py $W/soled.npz $W/soled_m.npz 1.5e-4 && mv -f $W/soled_m.npz $W/soled.npz
  "$PY" -c "import numpy as np; z=np.load('$W/soled.npz'); np.save('$W/person_soled.npy', z['person'].astype(np.int8))"
  rm -f $C/parts/groom.npz $C/parts/bride.npz
  "$PY" scripts/fig.py parts $J $W/soled.npz $C/parts --person $W/person_soled.npy --names groom,bride --no-sole-check
  "$PY" scripts/f1/cap_fill.py $C/parts; fi
echo CHAIN_DONE

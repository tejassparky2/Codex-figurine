#!/usr/bin/env bash
# couple_bust_glasses_saree colour round 1 (T7: one chain, numbers at the top of each step script).  From the repo root:
#   bash projects/couple_bust_glasses_saree/color_r1/run_r1.sh [FROM]   FROM = label|face|clean|eye|brow|bindi|glasses|bump|gates|renders
set -euo pipefail
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/couple_bust_glasses_saree; C=$J/color_r1; T=$C/tools; W=$C/work
PAL="skin=#E6BAA8,black=#0E0E10,white=#FFFFFF,brown=#8D4931,purple=#854C83,orange=#D67842,gold=#EFC13A,red=#BB1D11"
FROM=${1:-label}; go=0
run() { [[ $1 == "$FROM" ]] && go=1; [[ $go == 1 ]]; }
wf() { "$PY" scripts/f1/waitfor.py --ram 3 > /dev/null; }
# palette dE + pause-plan scans (P1) are run once by hand: tools/p0_palette.py, p1_plan.py, p1b_collide.py, p1c_split_eval.py, p1d_bands.py
if run label; then wf; "$PY" scripts/auto/auto_colour.py $J/intake/mesh.npz $W/a2.npz --job $J/JOB.yaml --rules $W/rules_r1.json; fi
if run face; then wf; "$PY" scripts/auto/face_features.py $W/a2.npz $W/f1.npz --palette "$PAL" --style semi_real \
  --parts hair,brows,eyes,corners,teeth --corner-length 0 --report $W/f1_report.json --debug $W/f1_dbg; fi
if run clean; then "$PY" -c "import numpy as np; z=np.load('$W/f1.npz'); np.save('$W/person0.npy', np.zeros(len(z['f']),np.int8))"
  wf; "$PY" scripts/colour_cleanup.py $W/f1.npz $W/c1.npz --config $W/cleanup.json --person $W/person0.npy; fi
if run eye; then "$PY" $T/e2_neareye.py $W/c1.npz $W/e2.npz; fi          # bride near eye on the sculpted opening (GAP)
if run brow; then "$PY" $T/e3_nearbrow.py $W/e2.npz $W/e3.npz; fi        # bride near brow = clay stroke band (GAP)
if run bindi; then "$PY" $T/e4_bindi.py $W/e3.npz $W/e4.npz 440 88 1.1; fi
if run glasses; then cp $W/person0.npy $W/person0b.npy 2>/dev/null || true
  "$PY" -c "import numpy as np; z=np.load('$W/e4.npz'); np.save('$W/person0b.npy', np.zeros(len(z['f']),np.int8))"
  wf; "$PY" scripts/colour_cleanup.py $W/e4.npz $W/c2.npz --config $W/cleanup2.json --person $W/person0b.npy; fi
  # g1_frame.py (frame by relief, lens holes black -> skin) was tried and REJECTED: 2.2 mm2, skin dashes on the rim walls
if run bump; then wf; "$PY" scripts/qa/bump_gate.py $W/c2.npz --palette "$PAL" --out $W/bump_c2.json --parts $W/clay_parts.npz \
  --fix $W/b1.npz --fix-majority gold --fix-from skin || true; cp $W/b1.npz $W/bust_r1.npz; fi
if run gates; then wf; "$PY" scripts/qa/face_gate.py $W/b1.npz --palette "$PAL" --out $W/face_gate_b1.json || true
  wf; "$PY" scripts/clay_check.py $W/b1.npz $W/clay_b1 --relief-labels 6 --palette "#E6BAA8,#0E0E10,#FFFFFF,#8D4931,#854C83,#D67842,#EFC13A,#BB1D11" || true
  for who in groom bride; do "$PY" scripts/qa/eye_rules.py $W/b1.npz $W/frames.json $who --style semi_real --json $W/eye_rules_$who.json --png $W/eye_rules_$who.png || true; done
  "$PY" scripts/fragile_gate.py $W/b1.npz -o $W/fragile_glasses --frame-labels 1 --box -45 12 -28 12 90 110 || true   # baseline, no slice
  "$PY" -c "import numpy as np; z=np.load('$W/b1.npz'); np.save('$W/b1_protect.npy', z['protect'].astype(bool))"
  wf; "$PY" scripts/autocheck.py $W/b1.npz --palette $W/palette.json --protect $W/b1_protect.npy --report $W/autocheck_b1.json --sheet $W/autocheck_b1.jpg || true; fi
if run renders; then wf; "$PY" $T/r1_renders.py $W/bust_r1.npz $C/renders; fi

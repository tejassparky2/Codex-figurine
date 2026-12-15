#!/bin/bash
# r9b: r9 + the skin film on the strip coil top recoloured black (r9b_film.npy), joint re-solved at x 6..34 from r9_h.npy:
#   R9_RECOLOR=r9b_film.npy R9_OUT=r9b R9_X=6,34 R9_START=r9_h.npy $PY r9_joint.py
# before: $PY r6_split.py b8r9 (state dump r9_state.npz + r6b8r9_* = r8 rebuilt) ; $PY r9_joint.py (r9b_h.npy, ~10 min)
# usage: bash r9_run.sh [split|check|all] ; then TAG=r9 $PY r5_renders.py r9g saint,part1,pot "[0,-10.3,115.6]" "[2,-14.3,58.1]" ;
#        $PY r9_sections.py ../renders/r9_loop_sections.png 22,16,-25 r7:.. r8:.. r9:.. ; $PY r9_fixes.py
set -e
PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; S=../../../../scripts
PALETTE="skin=#8D4931,orange=#F9A800,red=#BB1D11,white=#F4F4F2,black=#141416,gold=#D4AF37,brown=#4C2C21"
if [ "$1" != "check" ]; then
R9_H=r9b_h.npy R9_TAG=r9b R9_RECOLOR=r9b_film.npy $PY r6_split.py b8r9 > r9b_split.log 2>&1; tail -3 r9b_split.log
$PY r7_vis.py r9b_saint.npz r9b_serpent.npz r5_pot.npz
$PY r7_post.py r9b_saint.npz r9b_serpent.npz r9b_saint0.npz r9bg_part1.npz --keep-visible; cp r7_post.json r9b_post.json
$PY r6_fix.py r9b_saint0.npz r9b_saintf.npz > r9b_fix.log
$PY $S/auto/edge_cut.py r9b_saintf.npz r9bg_saint.npz --zone=-10,10,-20,0,112,122 --sigma 0.5 --drift 0.5 --band 0.9 --pairs black:white --palette "$PALETTE" --no-protect > r9b_edge.log 2>&1
$PY - <<'PYEOF'
import numpy as np
a = np.load("r9b_saintf.npz"); z = dict(np.load("r9bg_saint.npz")); p = z["parent"].astype(np.int64)
z["cap"] = a["cap"][p]; z["newcap"] = a["newcap"][p]; np.savez("r9bg_saint.npz", **z)
print("r9bg_saint faces", len(z["f"]))
PYEOF
R9_OUT=r9b R9_KEEP_BLACK=12.5,28.5,1.5,12,61.5,65.5 $PY r9_keep_look.py r8g_saint.npz r8g_part1.npz r9bg_saint.npz r9bg_part1.npz     # r8 colours back on faces that changed part
$PY r8_pot.py r5_pot.npz r9bg_saint.npz r9bg_pot.npz -0.6,-0.48,0.641            # pot re-carved on its r8 path against the r9 saint
$PY r7_loops_strength.py r9bg_saint.npz r9b_loops.json                           # sampled table (share of FACES x area)
$PY r9_loops_table.py r9b_loops_table.json r7:r7g_saint.npz r8:r8g_saint.npz r9:r9g_saint.npz r9b:r9bg_saint.npz   # every face, by area and cause
$PY r9_walls.py r9b_walls.json r9bsaint:r9bg_saint.npz r9bpart1:r9bg_part1.npz      # both parts, all colours
fi
if [ "$1" != "split" ]; then
$PY r7_scan.py r9bg_saint.npz r9b_scan_saint.json -45,-48,-50,-55,0 --turns 0 > r9b_scan_saint.log 2>&1 &
$PY r7_scan.py r9bg_part1.npz r9b_scan_part1.json 0,-15,-30,-45,-48 --turns 0 > r9b_scan_part1.log 2>&1 &
$PY $S/qa/glue_fit.py r9bg_saint.npz r9bg_part1.npz r9bg_pot.npz --pairs --slide --names saint,part1,pot --json r9b_glue.json > r9b_glue.log 2>&1 || true
wait
$PY r8_diff.py r8g_saint.npz r8g_part1.npz r8g_pot.npz r9bg_saint.npz r9bg_part1.npz r9bg_pot.npz r9b_diff.json > r9b_diff.log 2>&1
tail -2 r9b_scan_saint.log | cut -c1-900; tail -2 r9b_scan_part1.log | cut -c1-900
fi

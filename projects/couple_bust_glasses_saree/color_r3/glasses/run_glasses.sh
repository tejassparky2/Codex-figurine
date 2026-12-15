#!/usr/bin/env bash
# r3 item 8, PROVEN S1 on the groom part: deepen_frame (rims deeper behind their own front outline) -> fuse70 hidden
# joins (GMAX_ARM=5 GMAX_LOW=4 GMAX_UP=4) -> fragile_gate at the print tilt (-45, no slice).  Lens blockers
# (block_lens_supports.py) work on the READY 3MF: applied when the READY file is built, not in this renders-only round.
set -e
cd "$(dirname "$0")/../../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; C3=projects/couple_bust_glasses_saree/color_r3; F70=projects/family_70th_birthday/color
"$PY" scripts/f1/waitfor.py --ram 3 > /dev/null
"$PY" $F70/tools_ac/deepen_frame.py $C3/work/g_glass_in.npz $C3/glasses/parts/groom.npz --label 1 --seed -16.333 -14.591 101.639 --box -45 12 -28 12 90 110 --front -0.227 -0.966 -0.126 --depth 2.6
cp $C3/glasses/parts/groom.npz $C3/work/g_deep.npz
GMAX_ARM=5 GMAX_LOW=4 GMAX_UP=4 "$PY" $C3/glasses/tools_gf/fuse70.py groom 1
cp $C3/glasses/parts/groom.npz $C3/work/g_fused.npz
"$PY" scripts/fragile_gate.py $C3/work/g_fused.npz -o $C3/work/fragile_r3 --frame-labels 1 --box -45 12 -28 12 90 110 --tilt-x -45 || true

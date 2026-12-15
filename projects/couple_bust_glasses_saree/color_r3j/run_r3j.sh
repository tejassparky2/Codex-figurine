#!/usr/bin/env bash
# r3j (bride only; groom = the r3i file): gold neckline border, clean chest / blouse / saree, temple hairline, jaw / hair edge.  Renders only.
# Start = color_r3i/work/b_i1.npz: r3i after its face step (= the same face, eyes, brows, teeth as color_r3i/parts/bride.npz) but BEFORE its neck step,
# so the r3i purple patches never exist.  The bride's eyes are not touched (round r3k).
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/couple_bust_glasses_saree; C=$J/color_r3j; W=$C/work; T=$C/tools; P=$C/parts
mkdir -p $W $P $C/renders/final
# probes: $T/j0_views.py (lit / clay views), j1_probe.py (labels in a camera), j2_curv.py (clay crease map), j4_wall.py (the gate's wall skin)
"$PY" $T/j3_neck.py $J/color_r3i/work/b_i1.npz $W/b_j1.npz      # items 1 + 2
"$PY" $T/j5_hair.py $W/b_j1.npz $W/b_j2.npz                     # item 4, temple hairline (circle 3)
"$PY" $T/j6_jaw.py $W/b_j2.npz $W/b_j3.npz                      # item 5, jaw / hair (circle 6) + blouse lip beside her neck
"$PY" $T/j8_fold.py $W/b_j3.npz $W/b_j4.npz                     # item 2, skin rim of her glue face behind her hand + named crumbs (label-only; also runs on a later bride mesh)
"$PY" $T/j7_final.py $W/b_j4.npz $J/color_r3i/parts/bride.npz $P/bride.npz $J/color_r1/work/frames.json
"$PY" -c "import numpy as np; z=np.load('$J/color_r3i/parts/groom.npz'); np.savez('$P/groom.npz', **{k: z[k] for k in z.files})"
bash $C/gates.sh
"$PY" $J/color_r3h/tools/h9_faces.py $P/groom.npz $P/bride.npz $C/renders/final
"$PY" $J/color_r2/tools/r2_renders.py $J/color_r1/work/bust_r1.npz parts $P/groom.npz $P/bride.npz $C/renders/final
"$PY" $T/j9_sheets.py $J/approved/couple_bust_nobindi.png $J/color_r3i/parts/bride.npz $P/bride.npz $C/renders $P/groom.npz

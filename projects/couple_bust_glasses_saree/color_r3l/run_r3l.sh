#!/usr/bin/env bash
# r3l: bride lashes only, on the r3k parts (irises, whites, cut edges untouched).  Renders only.
cd "$(dirname "$0")/.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; K=color_r3l
THK=0.40 "$PY" $K/tools/l2_flatten.py color_r3k/parts/bride.npz color_r1/work/frames.json bride $K/work/b_m40.npz 0     # blades folded onto their base + whole shelf black
THK=0.70 "$PY" color_r3g/tools/g1_shelf.py $K/work/b_m40.npz color_r1/work/frames.json bride $K/work/b_l2.npz        # leftover thin fins joined to the lash -> black (0.144 mm2)
cp $K/work/b_l2.npz $K/parts/bride.npz; cp color_r3k/parts/groom.npz $K/parts/groom.npz
C="r3i=color_r3i/parts/bride.npz r3k=color_r3k/parts/bride.npz r3l=$K/parts/bride.npz clay_before=color_r3k/parts/bride.npz:grey clay_after=$K/parts/bride.npz:grey"
"$PY" $K/tools/l9_views.py $K/work/s_hero.jpg $C --groom color_r3k/parts/groom.npz --rows 1,2
"$PY" $K/tools/l9_views.py $K/work/s_front.jpg $C --rows 5,6,7,8        # stacked into renders/r3l_lash.jpg
"$PY" color_r3h/tools/h9_faces.py $K/parts/groom.npz $K/parts/bride.npz $K/renders/final
"$PY" color_r2/tools/r2_renders.py color_r1/work/bust_r1.npz parts $K/work/groom_render.npz $K/parts/bride.npz $K/renders/final   # groom_render = groom with brush_gold shown gold
bash $K/gates.sh

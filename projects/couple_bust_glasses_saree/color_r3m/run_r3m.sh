#!/usr/bin/env bash
# r3m: bride upper lashes = comb removed (membrane) + a band defined on the surface.  Start: r3k parts.  Renders only.
cd "$(dirname "$0")/.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; K=color_r3m
BAND=0.35 "$PY" $K/tools/m1_membrane.py color_r3k/parts/bride.npz $K/work/b_m1.npz      # lash patch -> membrane (positions only)
"$PY" $K/tools/m2_band.py $K/work/b_m1.npz $K/work/b_w0.6.npz 0.6 12                     # geodesic band 0.60 mm, field smoothed 12x, cut
cp $K/work/b_w0.6.npz $K/parts/bride.npz; cp color_r3k/parts/groom.npz $K/parts/groom.npz
C="r3k=color_r3k/parts/bride.npz r3l=color_r3l/parts/bride.npz r3m=$K/parts/bride.npz clay_before=color_r3k/parts/bride.npz:grey clay_after=$K/parts/bride.npz:grey"
"$PY" color_r3l/tools/l9_views.py $K/work/s_hero.jpg $C --groom color_r3k/parts/groom.npz --rows 1,2,3
"$PY" color_r3l/tools/l9_views.py $K/work/s_front.jpg $C --rows 5,6,7,8,9,10,11          # stacked into renders/r3m_lash.jpg
"$PY" color_r3h/tools/h9_faces.py $K/parts/groom.npz $K/parts/bride.npz $K/renders/final
"$PY" color_r2/tools/r2_renders.py color_r1/work/bust_r1.npz parts $K/work/groom_render.npz $K/parts/bride.npz $K/renders/final

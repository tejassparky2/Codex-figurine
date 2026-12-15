#!/usr/bin/env bash
# r3d (owner on r3c groom: "Where is men eyebrows and so many uncolored edges and eye white not following clay it still
# has skin color in eye").  GROOM ONLY, bride = r3c.  Renders only.  Start: color_r3c/parts/groom.npz.
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/couple_bust_glasses_saree; C=$J/color_r3d; W=$C/work; T=$C/tools; FR=$J/color_r1/work/frames.json
mkdir -p $W $C/parts $C/renders
# 0 glasses-only mask (the r3 groom_frame_d mask held kurta + glasses)
"$PY" $T/d0_glasses_mask.py $J/color_r3c/parts/groom.npz $W/glasses.npy
# 1 eyes: WHOLE sculpted opening (flood between the lid-margin valleys), iris 0.58 x H same radius, lash 0.45 + flick
OPEN=ridge K=0.58 TOPC=0.2 WIN=0.8 "$PY" $T/d2_eyes.py $J/color_r3c/parts/groom.npz $FR groom $W/g_e1.npz --exclude $W/glasses.npy
# 2 brows: dark texture (lum < 85) on the sculpted strand ridges above the top rim, solid + smooth, centroid projection
LUM=85 "$PY" $T/d1_brows.py $W/g_e1.npz $FR $W/glasses.npy $W/g_b2.npz
# 3 beard on the clay: strand roughness (3 views) -> skin gaps black within 1.2 mm of the old edge; nose/lips guarded
CLR=0.5 MOUTH=1.2 BAND=1.2 "$PY" $T/d3_beard.py $W/g_b2.npz $FR $W/glasses.npy $W/g_d1c.npz
MDEV=0.35 "$PY" $T/d4_csmooth.py $W/g_d1c.npz $FR $W/glasses.npy $W/g_d2c.npz         # proven csmooth on 4 crops
"$PY" $T/d5_islands.py $W/g_d2c.npz $FR $W/g_d3c.npz                                  # enclosed skin islands
"$PY" -c "import numpy as np; g=np.load('$W/glasses.npy'); s=np.load('$W/g_d2c_src.npy'); np.save('$W/glasses_dc.npy', g[s])"
"$PY" $J/color_r3/tools/t2b_holes.py $W/g_d3c.npz $FR groom $W/g_d4c.npz --exclude $W/glasses_dc.npy
RC=0.65 "$PY" $T/d6_close.py $W/g_d4c.npz $FR $W/glasses_dc.npy $W/g_d6b.npz            # close skin inlets < 1.3 mm
MDEV=0.35 "$PY" $T/d4_csmooth.py $W/g_d6b.npz $FR $W/glasses_dc.npy $W/g_d7b.npz
"$PY" $T/d5_islands.py $W/g_d7b.npz $FR $W/g_d8.npz
"$PY" -c "
import numpy as np
g=np.load('$W/glasses_dc.npy'); s=np.load('$W/g_d7b_src.npy'); np.save('$W/glasses_d.npy', g[s])
z=np.load('$W/g_d8.npz'); np.savez('$C/parts/groom.npz', v=z['v'], f=z['f'], l=z['l'], cap=z['cap'].astype(bool), src=z['src'])"
cp $J/color_r3c/parts/bride.npz $C/parts/bride.npz
bash $C/gates.sh
# sheets: r3c | r3d | clay per circle, 60 px/mm sweep, faces, hero
G0=$J/color_r3c/parts/groom.npz; G1=$C/parts/groom.npz; GL=$W/glasses.npy,$W/glasses_d.npy
export TAGB=r3c TAGA=r3d
"$PY" $T/qh.py $W/fx_b.jpg $G0 $G1 $GL --px 440 "EYE L glasses hidden;-23.077,-8.406,100.552;3;13.2;0" "EYE R glasses hidden;-9.524,-11.478,99.644;3;13.2;0"
"$PY" $T/qh.py $W/fx_a.jpg $G0 $G1 $GL --show-frame --px 440 "BROWS front y13;-16.3,-10.5,102.5;7;13.2;0" "BROWS y+35;-16.3,-10.5,102.5;7;48.2;0" "BROWS y-35;-16.3,-10.5,102.5;7;-21.8;0" "CHEEK circle A;-28,-4,90;4;55;0" "CHEEK circle B;-4,-10,88;4;-25;0" "MOUTH moustache top;-13,-13.5,90.5;3.5;13.2;0" "MOUTH lip edge+corners;-13,-12.5,88;4;13.2;-15" "BEARD front;-15,-12,88;9;13.2;0"
for y in 13.2 48.2 -21.8 73.2 -46.8; do "$PY" $T/qh.py $W/sw_$y.jpg $G0 $G1 $GL --show-frame --px 480 "up y$y;-16.3,-10,101;4;$y;0" "lowL y$y;-22,-9,88;4;$y;0" "lowR y$y;-9,-12,88;4;$y;0" "chin y$y;-16,-12,83;4;$y;0"; done
"$PY" $J/color_r3/tools/t9_sheets.py $G0 $J/color_r3c/parts/bride.npz $G1 $C/parts/bride.npz $W/sheets faces
cp $W/sheets/r3_faces.jpg $C/renders/r3d_faces.jpg
mkdir -p $W/r2style; "$PY" $J/color_r2/tools/r2_renders.py $J/color_r1/work/bust_r1.npz parts $G1 $C/parts/bride.npz $W/r2style
cp $W/r2style/r2_hero_front.png $C/renders/r3d_hero_front.png
# stitch: fx_b over fx_a -> renders/r3d_groom_fixes.jpg ; sw_* side by side -> renders/r3d_sweep_60px.jpg (see SESSION_LOG)

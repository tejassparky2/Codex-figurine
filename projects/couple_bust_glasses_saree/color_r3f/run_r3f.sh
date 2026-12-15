#!/usr/bin/env bash
# r3f (owner on r3e: groom eyes accepted, "bride eyes still looks not fixed"): BRIDE eyes only, renders only.
# Start: color_r3e/parts/bride.npz (= r3c bride).  Groom = color_r3e/parts/groom.npz, untouched (copied).
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/couple_bust_glasses_saree; C=$J/color_r3f; W=$C/work; T=$C/tools; FR=$J/color_r1/work/frames.json
mkdir -p $W $C/parts $C/renders
# eyes in HER front camera (her frame): r3e OPEN=sphere trace + measured clay corners (f0_crops.py rulers on the first
# _trace.png: her l outer (250,318), her r inner (272,403) px of that eye's raster), K 0.58 / lash 0.40 (H 1.735 < 1.8),
# lash from 12 % off the inner corner, 3D band (fins > lash + 0.12 mm from the lid margin -> skin), crumbs < 0.06 mm2
T0=0.12 IMIN=0.06 BAND3D=0.12 CORNERS="l_out=250,318;r_in=272,403" LASH=0.40 WIN=1.3 LIDS=0 HULL=0 OPEN=sphere TB=99 PPM=100 \
  "$PY" $T/f1_eyes.py $J/color_r3e/parts/bride.npz $FR bride $W/b_i2.npz
"$PY" $J/color_r3/tools/t2b_holes.py $W/b_i2.npz $FR bride $W/b_i3.npz
"$PY" -c "
import numpy as np; b=np.load('$W/b_i3.npz'); np.savez('$C/parts/bride.npz', v=b['v'], f=b['f'], l=b['l'], cap=b['cap'].astype(bool), brush_gold=b['brush_gold'].astype(bool))"
cp $J/color_r3e/parts/groom.npz $C/parts/groom.npz
bash $C/gates.sh
# sheets: faces (r3c top / r3f bottom), hero (r2_renders with r3c bride -> r2c, with r3f -> r2style; crop (730,410,910,545) x3),
# lit eyes r3c | r3f | clay at her front (qh.py, TAGB=r3c TAGA=r3f, nomask.npy = zeros), yaws +-35 / +-60, lash options
"$PY" $T/f3_faces.py $J/color_r3e/parts/bride.npz $C/parts/bride.npz $C/renders/r3f_faces.jpg r3c r3f
mkdir -p $W/r2style $W/r2c
"$PY" $J/color_r2/tools/r2_renders.py $J/color_r1/work/bust_r1.npz parts $C/parts/groom.npz $C/parts/bride.npz $W/r2style
"$PY" $J/color_r2/tools/r2_renders.py $J/color_r1/work/bust_r1.npz parts $C/parts/groom.npz $J/color_r3e/parts/bride.npz $W/r2c

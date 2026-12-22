#!/bin/bash
# r8b (2026-12-20): r8 + gaze (both irises +0.46 mm toward her left = toward the dog, as the art), lash from the inner corner (tapered),
# hidden black under the lids -> white / skin, her right lower-lid teeth smoothed (clay_smooth, eyeball fixed), teeth band capped (no corner flap).
# Rebuilds color_r8/work/final_r8b.npz from color_r7/work/final_r7b.npz.  ~3 min.
set -e
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/scarf_lady_labrador
T=$J/color_r8/tools; W=${W:-$J/color_r8/work}; T7=$J/color_r7/tools; IN=$J/color_r7/work/final_r7b.npz
[ -f $W/frame_r8.json ] || $P $T/f0_frame.py $IN $W/frame_r8.json
IRIS_DA=0.46 DEEPFIX=1 LASH_T0=0 LASH_TAPER=0.15 OUT_KEEP=1.4 $P $T/f3_eyes.py $IN $W/b1.npz
STUB=0 $P $T/t4_lidsmooth.py $W/b1.npz $W/b2.npz 0.30 0.30 1.2
$P $T7/islands.py $W/b2.npz -40.4,-33.2,-42.4,-35.2,117.6,124.0 0.03 --fix $W/b3a.npz
$P $T7/islands.py $W/b3a.npz -31.4,-21.6,-39.0,-31.8,120.6,127.6 0.03 --fix $W/b3.npz
$P $T/t1_band.py $W/b3.npz $W/rt_r8b_teeth.json 0.0 0.14
$P $R/scripts/auto/retouch.py apply $W/b3.npz $W/b4.npz $W/rt_r8b_teeth.json
$P $J/color_r5b/tools/r5b_final.py $W/b4.npz $W/final_r8b.npz
# outer corners: hidden skin sides of the sculpted lash flick -> black (t5_corner), then colour crumbs < 0.06 mm2 merged in a 1.8 mm box at each corner
mv -f $W/final_r8b.npz $W/b5.npz
$P $T/t5_corner.py $W/b5.npz $W/c1.npz 0.8 0.02
$P $T7/islands.py $W/c1.npz -39.43,-37.63,-39.11,-37.31,119.36,121.16 0.06 --fix $W/c2a.npz
$P $T7/islands.py $W/c2a.npz -25.08,-23.28,-34.61,-32.81,124.58,126.38 0.06 --fix $W/c2.npz
$P $J/color_r5b/tools/r5b_final.py $W/c2.npz $W/final_r8b.npz

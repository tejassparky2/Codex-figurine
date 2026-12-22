#!/bin/bash
# r8 (2026-12-20): her two eyes redone with the PROVEN semi-real method (PROVEN_METHODS C3, RULES 4.10, port of
# couple_green_saree/color_r1e/e2_eyes.py) + the teeth valleys under her upper crowns.  Rebuilds color_r8/work/final_r8.npz from
# color_r7/work/final_r7b.npz.  ~2 min (+4 min if the face frame must be measured again) + gates ~3 min.
set -e
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/scarf_lady_labrador
T=$J/color_r8/tools; W=$J/color_r8/work; T7=$J/color_r7/tools; IN=$J/color_r7/work/final_r7b.npz
PAL="#E6BAA8,#1C1C20,#F4F4F2,#01387B,#FFCC33,#8C979D,#D7CAAB,#F1B3C0"; NM=skin,black,white,blue,yellow,grey,cream,pink
# 0 face frame measured on the mesh (mirror plane, 0.42 mm cost; the r7 frame was 30 deg off her face) -> work/frame_r8.json
[ -f $W/frame_r8.json ] || $P $T/f0_frame.py $IN $W/frame_r8.json
# 1 eyes: reset black/white in each eye zone (brows kept, BROW_GAP 0.55) -> ONE mean almond (W 4.62, Hu 0.752, Hl 0.242) mirrored on each
#   eye's own corners (measured on the clay, f3_eyes.py EYES), iris r 0.577 = 0.58 x opening, centred, clipped by the lids, lash 0.42 mm
#   band outside the upper lid, ends square, 0.6 mm tail at 22 deg past each outer corner, cut with face_trace.cut_split
OUT_KEEP=1.4 $P $T/f3_eyes.py $IN $W/e1.npz
# 2 one-colour islands < 0.03 mm2 left by the cut, one box per eye -> surrounding colour
$P $T7/islands.py $W/e1.npz -40.4,-33.2,-42.4,-35.2,117.6,124.0 0.03 --fix $W/e3a.npz
$P $T7/islands.py $W/e3a.npz -31.4,-21.6,-39.0,-31.8,120.6,127.6 0.03 --fix $W/e3.npz
# 3 teeth (owner "Even theeth has skin color in it"): skin valleys under/between her upper crowns, down to the smooth lower envelope of the
#   crown tips (picture view yaw 0 elev 7) -> white, with retouch.py (deep 0.12 = front faces only)
$P $T/t1_band.py $W/e3.npz $T/rt_r8_teeth.json 0.0 0.14
$P $R/scripts/auto/retouch.py apply $W/e3.npz $W/t1e.npz $T/rt_r8_teeth.json
# 4 final keys / dtypes as final_r7b, open / non-manifold edges printed
$P $J/color_r5b/tools/r5b_final.py $W/t1e.npz $W/final_r8.npz
# 5 gates + our own measurement + pictures
M=$W/final_r8.npz
$P $R/scripts/qa/eye_rules.py $M $W/frame_r8.json her --style semi_real --png $W/er_r8.png --json $W/er_r8.json > $W/er_r8.txt 2>&1 || true
$P $R/scripts/qa/bare_edge.py $M $W/be_r8_her.json --zone=-60,-12,-66,-8,100,150 --names $NM --sheet $W/be_r8_her.jpg --palette "$PAL" --faces $W/be_r8_her.npz --top 40 > $W/be_r8_her.txt 2>&1 || true
$P $T/f5_measure.py $M $W/measure_r8.json
O=$J/renders/r8; E=-39,-25,-44,-30,115,129; H=-44,-22,-49,-27,113,135; MB=-37,-21,-42,-26,106,120; PICS=$J/color_r5/tools/pics.py
$P $PICS $O/eyes_close.jpg $M e0:0:$E eL35:35:$E eR35:-35:$E eL60:60:$E eR60:-60:$E
$P $PICS $O/face_close.jpg $M --noclay f0:0:$H fL35:35:$H fR35:-35:$H fL60:60:$H fR60:-60:$H
$P $PICS $O/mouth.jpg $M --size 900x700 m0:0:$MB mL35:35:$MB mR35:-35:$MB mL60:60:$MB mR60:-60:$MB

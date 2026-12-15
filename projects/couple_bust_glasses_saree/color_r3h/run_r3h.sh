#!/usr/bin/env bash
# r3h (owner 2026-12-16, 4 circles on the groom's beard: "All should be stable and uniform"): DESIGNED beard outline, groom
# only, renders only.  Start: color_r3g/parts/groom.npz.  Bride = the r3g copy.
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/couple_bust_glasses_saree; C=$J/color_r3h; W=$C/work; T=$C/tools
mkdir -p $W $C/parts $C/renders/final
# probe (labels + lit clay in the hero front camera) used to read the control points: $T/h0_probe.py, h0_overlay.py
# design: 3 regions skin -> black (cheek_L, cheek_R, lip_lower), control points in $T/h1_spec.json (u = world x, v = world z)
"$PY" scripts/beard_outline.py $J/color_r3g/parts/groom.npz $T/h1_spec.json $W/g_h1.npz --sheet $W/g_h1_sheet.jpg
"$PY" -c "
import numpy as np
g=np.load('$W/g_h1.npz'); np.savez('$C/parts/groom.npz', v=g['v'], f=g['f'], l=g['l'], cap=g['cap'].astype(bool), src=g['src'])
b=np.load('$J/color_r3g/parts/bride.npz'); np.savez('$C/parts/bride.npz', **{k: b[k] for k in b.files})"
bash $C/gates.sh
# sheets: r3g | r3h | clay (whole mouth + each circle at yaw 0 / +-35), the design on the clay, hero + turnaround + faces crop
TAGB=r3g TAGA=r3h "$PY" $J/color_r3d/tools/qh.py $C/renders/r3h_beard_before_after.jpg $J/color_r3g/parts/groom.npz $C/parts/groom.npz $J/color_r3g/work/nomask_g.npy --show-frame --px 420 \
 "whole mouth;-16,-12,88;11;0;0" "whole mouth;-16,-12,88;11;35;0" "whole mouth;-16,-12,88;11;-35;0" \
 "circle 1 moustache end (viewer L);-23.5,-9.07,91.8;3.5;0;0" "circle 1;-23.5,-9.07,91.8;3.5;35;0" "circle 1;-23.5,-9.07,91.8;3.5;-35;0" \
 "circle 2 L corner pocket;-26.8,-6.4,88.8;3.5;0;0" "circle 2;-26.8,-6.4,88.8;3.5;35;0" "circle 2;-26.8,-6.4,88.8;3.5;-35;0" \
 "circle 3 wedge under lip;-22.6,-7.37,85.6;3.5;0;0" "circle 3;-22.6,-7.37,85.6;3.5;35;0" "circle 3;-22.6,-7.37,85.6;3.5;-35;0" \
 "circle 4 R corner pocket;-6.2,-10.24,87.0;3.5;0;0" "circle 4;-6.2,-10.24,87.0;3.5;35;0" "circle 4;-6.2,-10.24,87.0;3.5;-35;0"
TAGB=r3g TAGA=r3h "$PY" $J/color_r3d/tools/qh.py $C/renders/r3h_mouth_yaws.jpg $J/color_r3g/parts/groom.npz $C/parts/groom.npz $J/color_r3g/work/nomask_g.npy --show-frame --px 660 \
 "mouth;-16,-12,88;11;0;0" "mouth;-16,-12,88;11;35;0" "mouth;-16,-12,88;11;-35;0" "mouth;-16,-12,88;11;60;0" "mouth;-16,-12,88;11;-60;0"
"$PY" $T/h2_design_sheet.py $J/color_r3g/parts/groom.npz $T/h1_spec.json $C/renders/r3h_design.jpg
"$PY" $J/color_r2/tools/r2_renders.py $J/color_r1/work/bust_r1.npz parts $C/parts/groom.npz $C/parts/bride.npz $C/renders/final
"$PY" -c "
from PIL import Image
Image.open('$C/renders/final/r2_hero_front.png').crop((420,330,1020,640)).resize((1200,620), Image.LANCZOS).save('$C/renders/final/faces_crop.png')"

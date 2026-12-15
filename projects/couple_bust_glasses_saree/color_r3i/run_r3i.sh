#!/usr/bin/env bash
# r3i (owner circles, no words: 6 on the bride's face, 3 on the groom's face, the bride's neckline on the hero).  Renders only.
# Start: color_r3h/parts/{groom,bride}.npz.  Every change is a designed region of scripts/beard_outline.py (specs in tools/).
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/couple_bust_glasses_saree; C=$J/color_r3i; W=$C/work; T=$C/tools; BO=scripts/beard_outline.py
mkdir -p $W $C/parts $C/renders/final
# probes used to read the control points: $T/i0_probe.py IN.npz OUT.png front|bride|yawNN u0,u1,v0,v1 PPM
"$PY" $BO $J/color_r3h/parts/bride.npz $T/i1_bride_face.json $W/b_i1.npz --sheet $W/b_i1_sheet.jpg   # circles 1-6, her face frame
"$PY" $BO $W/b_i1.npz $T/i2_bride_neck.json $W/b_i2.npz --sheet $W/b_i2_sheet.jpg                   # B7, hero front camera
"$PY" $BO $J/color_r3h/parts/groom.npz $T/i3_groom.json $W/g_i3.npz --sheet $W/g_i3_sheet.jpg        # G1 quad, G2, G3, hero front
"$PY" $BO $W/g_i3.npz $T/i4_groom_side.json $W/g_i4.npz --sheet $W/g_i4_sheet.jpg                   # G1 sideburn edge, yaw 60
"$PY" -c "
import numpy as np
g=np.load('$W/g_i4.npz'); np.savez('$C/parts/groom.npz', v=g['v'], f=g['f'], l=g['l'], cap=g['cap'].astype(bool), src=g['src'])
b=np.load('$W/b_i2.npz'); np.savez('$C/parts/bride.npz', v=b['v'], f=b['f'], l=b['l'], cap=b['cap'].astype(bool), brush_gold=b['brush_gold'].astype(bool))"
bash $C/gates.sh
"$PY" $T/i9_circles.py $C/renders
"$PY" $J/color_r3h/tools/h9_faces.py $C/parts/groom.npz $C/parts/bride.npz $C/renders/final
"$PY" $J/color_r2/tools/r2_renders.py $J/color_r1/work/bust_r1.npz parts $C/parts/groom.npz $C/parts/bride.npz $C/renders/final
"$PY" -c "
from PIL import Image
Image.open('$C/renders/final/r2_hero_front.png').crop((420,330,1020,640)).resize((1200,620), Image.LANCZOS).save('$C/renders/final/faces_crop.png')"

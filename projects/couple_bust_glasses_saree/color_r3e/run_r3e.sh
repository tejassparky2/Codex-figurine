#!/usr/bin/env bash
# r3e (owner on the r3d FRONT view: "Still don't fit whole eye correctly"): groom eyes + chin bay only, renders only.
# Start: color_r3d/parts/groom.npz.  Bride = r3c (copied from color_r3d/parts/bride.npz; color_r3c is packed).
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/couple_bust_glasses_saree; C=$J/color_r3e; W=$C/work; T=$C/tools; GD=$J/color_r3d/work/glasses_d.npy
mkdir -p $W $C/parts $C/renders
# owner camera = the hero front (world yaw 0, elev 0): frame axes right +x, up +z, normal -y, the groom's eye points
"$PY" -c "
import json; fr=json.load(open('$J/color_r1/work/frames.json')); g=dict(fr['groom'])
g.update(right=[1.0,0,0], up=[0,0,1.0], normal=[0,-1.0,0]); fr['groom']=g; json.dump(fr, open('$W/frames_front.json','w'), indent=1)"
# eyes: cornea dome fit -> sclera fit round it -> almond constraint (rows of the cornea, step <= 2 px, narrows outside
# the cornea, stops at the corner pinch) = the sculpted opening corner to corner; K by RULES 4.10 (H 1.87 -> 0.8)
TB=99 LIDS=0 HULL=0 OPEN=sphere TOPC=0.2 WIN=0.8 PPM=100 "$PY" $T/e1_eyes.py $J/color_r3d/parts/groom.npz $W/frames_front.json groom $W/g_e8.npz --exclude $GD
"$PY" $J/color_r3/tools/t2b_holes.py $W/g_e8.npz $W/frames_front.json groom $W/g_e9.npz --exclude $GD
# chin bay under the lower lip at the right mouth corner: lip line = straight continuation of the beard top edge
DEG=2 "$PY" $T/e2_chin.py $W/g_e9.npz $W/g_c3.npz -13.08,-12.68,83.83 13.2
"$PY" $T/e3_bay_smooth.py $W/g_c3.npz $GD $W/g_c4.npz -12.6,-10.01,83.85 2.5
"$PY" -c "
import numpy as np
g=np.load('$GD'); s=np.load('$W/g_c4_src.npy'); np.save('$W/glasses_e.npy', g[s])
z=np.load('$W/g_c4.npz'); np.savez('$C/parts/groom.npz', v=z['v'], f=z['f'], l=z['l'], cap=z['cap'].astype(bool), src=z['src'])"
cp $J/color_r3d/parts/bride.npz $C/parts/bride.npz
bash $C/gates.sh
# sheets (stitching: see SESSION_LOG r3e): trace png + lit eyes -> r3e_eye_trace.jpg; hero crop (430,300,750,470)
# r3d over r3e -> r3e_hero_front.png; lit_on2 + lit_off2 -> r3e_eyes_glasses_on_off.jpg; t9 faces -> r3e_faces.jpg
G0=$J/color_r3d/parts/groom.npz; G1=$C/parts/groom.npz; GL=$GD,$W/glasses_e.npy; export TAGB=r3d TAGA=r3e
"$PY" $J/color_r3d/tools/qh.py $W/lit_eyes.jpg $G0 $G1 $GL --px 480 "eye L (viewer left) front, glasses off;-23.077,-8.406,100.552;3;0;0" "eye R (viewer right) front, glasses off;-9.524,-11.478,99.644;3;0;0"
"$PY" $J/color_r3/tools/t9_sheets.py $G0 $J/color_r3d/parts/bride.npz $G1 $C/parts/bride.npz $W/sheets faces
mkdir -p $W/r2style; "$PY" $J/color_r2/tools/r2_renders.py $J/color_r1/work/bust_r1.npz parts $G1 $C/parts/bride.npz $W/r2style

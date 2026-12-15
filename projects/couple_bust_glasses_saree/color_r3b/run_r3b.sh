#!/usr/bin/env bash
# couple_bust_glasses_saree colour round 3b (owner "fix all"; coordinator decisions 2026-12-15: glue = keep the matching
# curved faces, bride eye_rules = checker limit, fix the lower-lid white).  RENDERS ONLY (no READY, no slice).
# From the repo root:  bash projects/couple_bust_glasses_saree/color_r3b/run_r3b.sh
set -euo pipefail
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/couple_bust_glasses_saree; C=$J/color_r3b; T=$C/tools; W=$C/work; FR=$J/color_r1/work/frames.json
# 1 bride: lower-lid ledge white -> skin + lid csmooth, palm / chest / sleeve / stud csmooth (couple r8 csmooth.py on crops)
"$PY" $T/b1_bride.py $J/color_r3/parts/bride.npz $FR $W/b1.npz
# 2 bride: white crumbs below the ledge -> skin.  B2 (hand-end bangle flood) REJECTED: gold ran onto the hand (q_b2.jpg)
B2=0 "$PY" $T/b2_bride.py $W/b1.npz $FR $W/b2n.npz
"$PY" -c "
import numpy as np, shutil
b=np.load('$W/b2n.npz'); np.savez('$C/parts/bride.npz', v=b['v'], f=b['f'], l=b['l'], cap=b['cap'].astype(bool), brush_gold=b['brush_gold'].astype(bool))
shutil.copy('$J/color_r3/parts/groom.npz', '$C/parts/groom.npz')"
# 3 gates (bride; groom unchanged = r3 numbers) + sheets
bash $C/gates.sh
"$PY" $T/strand_classes.py groom $J/color_r3/work/autocheck_groom.json $W/strands_groom.json
"$PY" $T/strand_classes.py bride $W/autocheck_bride.json $W/strands_bride.json
"$PY" $T/q.py $C/renders/r3b_fixes.jpg $J/color_r3/parts/bride.npz $C/parts/bride.npz --px 480 \
  "her R eye yaw0;12.6,-22.0,90.0;4;72.2;0" "her eyes yaw+35;10.8,-16.4,90.6;4;107.2;0" "her eyes yaw-35;10.8,-16.4,90.6;4;37.2;0" \
  "saree folds by palm;0,-6,40;4;45;0" "chest border;17.2,-14.7,58;4;90;30" "front sleeve end;30,-50,16;4;-30;-40" \
  "front sleeve end 2;24,-46,19;4;-60;-20" "jhumka stud;31.3,-23.4,80.4;4;40;0" "bangle stack end;-12,-14,22;4;60;0"
"$PY" $T/q.py $W/q_groom_corners.jpg $C/parts/groom.npz $C/parts/groom.npz --clay --px 480 \
  "groom R eye 60px;-9.524,-11.478,99.644;4;13.2;0" "groom L eye 60px;-23.077,-8.406,100.552;4;13.2;0" "groom eyes 8px (print 1:1);-16.3,-10.5,99.5;30;13.2;0"
"$PY" $J/color_r3/tools/t9_sheets.py $J/color_r3/parts/groom.npz $J/color_r3/parts/bride.npz $C/parts/groom.npz $C/parts/bride.npz $W/sheets faces
cp $W/sheets/r3_faces.jpg $C/renders/r3b_faces.jpg
"$PY" $J/color_r2/tools/r2_renders.py $J/color_r1/work/bust_r1.npz parts $C/parts/groom.npz $C/parts/bride.npz $W/r2style
cp $W/r2style/r2_hero_front.png $C/renders/r3b_hero_front.png; cp $W/r2style/r2_turnaround.jpg $C/renders/r3b_turnaround.jpg

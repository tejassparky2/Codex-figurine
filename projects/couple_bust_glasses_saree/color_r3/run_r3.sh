#!/usr/bin/env bash
# couple_bust_glasses_saree colour round 3 (owner 2026-12-15: "Yes fix all for bust").  RENDERS ONLY (no READY, no slice).
# From the repo root:  bash projects/couple_bust_glasses_saree/color_r3/run_r3.sh
set -euo pipefail
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/couple_bust_glasses_saree; R2=$J/color_r2/parts; C=$J/color_r3; T=$C/tools; W=$C/work; FR=$J/color_r1/work/frames.json
PAL="skin=#E6BAA8,black=#0E0E10,white=#FFFFFF,brown=#8D4931,purple=#854C83,orange=#D67842,gold=#EFC13A,red=#BB1D11"
PALH="#E6BAA8,#0E0E10,#FFFFFF,#8D4931,#854C83,#D67842,#EFC13A,#BB1D11"
EG="-- -23.077,-8.406,100.552,3 -9.524,-11.478,99.644,3"; EB="-- 9.0,-10.8,91.2,3 12.6,-22.0,90.0,3"
# 0 masks: the groom's glasses frame (r1 g1 'frame') via src
"$PY" -c "import numpy as np; g=np.load('$J/color_r1/work/g1.npz')['frame']; z=np.load('$R2/groom.npz'); np.save('$W/groom_frame.npy', g[z['src']])"
# 1 eyes, first pass (groom on the r2 part; superseded by step 4 on the clay eyeball) + nose rim
"$PY" $T/t1_eyes.py $R2/groom.npz $FR groom $W/g_eyes.npz --exclude $W/groom_frame.npy
"$PY" $T/t2_specks.py $W/g_eyes.npz $W/g_eyes2.npz --only 0,1,2 $EG
"$PY" $T/t2b_holes.py $W/g_eyes2.npz $FR groom $W/g_eyes2.npz --exclude $W/groom_frame.npy
RIM=0.80 "$PY" $T/t3_nose.py $W/g_eyes2.npz $FR $W/g_nose.npz
WIN=1.6 GROW=0.06 "$PY" $T/t1_eyes.py $R2/bride.npz $FR bride $W/b_eyes.npz          # OPEN=hull: almond under the sculpted lashes
"$PY" $T/t2_specks.py $W/b_eyes.npz $W/b_eyes2.npz --only 0,1,2 $EB
# 2 texture per face for face_features (landmarks), then corners variant A + hair wall
"$PY" -c "
import numpy as np; from scipy.spatial import cKDTree
w=np.load('$J/color_r1/work/bust_r1.npz'); fr=w['frgb']
g=dict(np.load('$W/g_nose.npz')); g['frgb']=fr[g['src']]; np.savez('$W/g_tex.npz', **g)
b=dict(np.load('$W/b_eyes2.npz')); _,j=cKDTree(w['v'][w['f']].mean(1)).query(b['v'][b['f']].mean(1), workers=-1); b['frgb']=fr[j]; np.savez('$W/b_tex.npz', **b)"
for p in g b; do
  "$PY" scripts/auto/face_features.py $W/${p}_tex.npz $W/${p}_corn.npz --palette "$PAL" --style semi_real --parts corners --corner-length 0 --corner-width 0.42 --refine-edge 0 --no-clay-snap --report $W/${p}_corn.json
  "$PY" scripts/auto/face_features.py $W/${p}_corn.npz $W/${p}_wall.npz --palette "$PAL" --style semi_real --parts wall --refine-edge 0 --no-clay-snap --report $W/${p}_wall.json
done
# 3 bride: re-apply the eye labels onto the cut (corner/wall) mesh by nearest face centre
"$PY" -c "
import numpy as np; from scipy.spatial import cKDTree
b=dict(np.load('$W/b_wall.npz')); e=np.load('$W/b_eyes2.npz'); cb=b['v'][b['f']].mean(1); ce=e['v'][e['f']].mean(1)
m=np.zeros(len(cb),bool)
for p in ((9.0,-10.8,91.2),(12.6,-22.0,90.0)): m|=np.linalg.norm(cb-p,axis=1)<3.2
_,j=cKDTree(ce).query(cb[m], workers=-1); L=b['l'].copy(); L[m]=e['l'][j]; b['l']=L; np.savez('$W/b_wall2.npz', **b)"
# 4 groom eyes on the CLAY eyeball (eye_rules interior + pointed corners), specks, holes
"$PY" -c "import numpy as np; g=np.load('$W/g_wall.npz'); fr=np.load('$W/groom_frame.npy'); np.save('$W/groom_frame_w.npy', fr[g['parent']])"
OPEN=clay GROW=0.12 WIN=1.6 "$PY" $T/t1_eyes.py $W/g_wall.npz $FR groom $W/g_eyes3.npz --exclude $W/groom_frame_w.npy
"$PY" $T/t2_specks.py $W/g_eyes3.npz $W/g_eyes4.npz --only 0,1,2 $EG
"$PY" $T/t2b_holes.py $W/g_eyes4.npz $FR groom $W/g_eyes4.npz --exclude $W/groom_frame_w.npy
"$PY" $T/t2_specks.py $W/g_eyes4.npz $W/g_eyes5.npz --maxa 0.12 --only 1,2 -- -23.077,-8.406,100.552,3.5 -9.524,-11.478,99.644,3.5
# 5 glasses S1: deepen_frame only (fuse70 REJECTED on this model: voxel blocks behind the lenses, rims 0.47 mm wider)
"$PY" -c "import numpy as np; z=np.load('$W/g_eyes5.npz'); np.savez('$W/g_glass_in.npz', v=z['v'], f=z['f'], l=z['l'].astype(np.int64), cap=z['cap'].astype(bool), src=z['src'].astype(np.int64))"
"$PY" projects/family_70th_birthday/color/tools_ac/deepen_frame.py $W/g_glass_in.npz $W/g_deep.npz --label 1 --seed -16.333 -14.591 101.639 --box -45 12 -28 12 90 110 --front -0.227 -0.966 -0.126 --depth 2.6
"$PY" $T/t2_specks.py $W/g_deep.npz $W/g_deep2.npz --maxa 0.15 --only 2 --majority -- -23.077,-8.406,100.552,3.5 -9.524,-11.478,99.644,3.5
"$PY" $T/t2_specks.py $W/g_deep2.npz $W/g_final.npz --maxa 0.4 --only 2 --to 0 -- -23.077,-8.406,100.552,3.5 -9.524,-11.478,99.644,3.5
"$PY" -c "
import numpy as np
z=np.load('$W/g_final.npz'); s=z['src']; g=np.load('$J/color_r1/work/g1.npz')['frame']; np.save('$W/groom_frame_d.npy', np.where(s>=0, g[np.maximum(s,0)], True))
np.savez('$C/parts/groom.npz', v=z['v'], f=z['f'], l=z['l'], cap=z['cap'].astype(bool), src=s)
b=np.load('$W/b_wall2.npz'); np.savez('$C/parts/bride.npz', v=b['v'], f=b['f'], l=b['l'], cap=b['cap'].astype(bool), brush_gold=b['brush_gold'].astype(bool))"
# 6 gates + sheets
"$PY" scripts/fragile_gate.py $W/g_deep.npz -o $W/fragile_deep --frame-labels 1 --box -45 12 -28 12 90 110 --tilt-x -45 || true
"$PY" scripts/qa/eye_rules.py $C/parts/groom.npz $FR groom --style semi_real --exclude $W/groom_frame_d.npy --json $W/eye_rules_groom.json --png $W/eye_rules_groom.png || true
"$PY" scripts/qa/eye_rules.py $C/parts/bride.npz $FR bride --style semi_real --json $W/eye_rules_bride.json --png $W/eye_rules_bride.png || true
"$PY" scripts/qa/glue_fit.py $C/parts/groom.npz $C/parts/bride.npz --names groom,bride --pairs --slide --json $W/glue_fit.json || true
"$PY" $T/t7_glue_planes.py $C/parts/groom.npz $W/glue_planes.json
for p in groom bride; do "$PY" scripts/clay_check.py $C/parts/$p.npz $W/clay_$p --palette "$PALH" || true
  "$PY" scripts/autocheck.py $C/parts/$p.npz --palette $W/palette.json --protect $W/${p}_cap.npy --report $W/autocheck_$p.json --sheet $W/autocheck_$p.jpg || true
  "$PY" scripts/qa/bump_gate.py $C/parts/$p.npz --palette "$PAL" --out $W/bump_$p.json || true
  "$PY" $J/color_r2/tools/s3_plan.py $C/parts/$p.npz; done
"$PY" $T/t9_sheets.py $R2/groom.npz $R2/bride.npz $C/parts/groom.npz $C/parts/bride.npz $C/renders
"$PY" $J/color_r2/tools/r2_renders.py $J/color_r1/work/bust_r1.npz parts $C/parts/groom.npz $C/parts/bride.npz $W/r2style
cp $W/r2style/r2_hero_front.png $C/renders/r3_hero_front.png; cp $W/r2style/r2_turnaround.jpg $C/renders/r3_turnaround.jpg

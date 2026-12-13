#!/bin/bash
# re-run every method from the baseline crops (cheap, seconds each), then the core scores.  usage: run_all.sh
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
X=projects/couple_green_saree/color_v8x
L=$X/lib
for w in groom bride; do
  $PY $L/score.py base $w $X/base/$w.npz --no-saw --no-hair > /dev/null 2>&1      # builds base/artcls_<w>.npz
  $PY $L/m1_ridge.py $w 2>&1 | grep "^$w" | cut -c1-200
  $PY $L/m2_hairheight.py $w 2>&1 | grep "^$w" | cut -c1-200
  $PY $L/m2_hairheight.py $w --local --out $X/m2_hairheight/${w}_local.npz 2>&1 | grep "^$w" | cut -c1-200
  $PY $L/m4_facefit.py $w 2>&1 | grep "^$w" | cut -c1-300
  $PY $L/m5_geodesic.py $w 2>&1 | grep "^$w" | cut -c1-200
  $PY $L/m8_gate.py $w 2>&1 | grep "^$w" | cut -c1-200
  $PY $L/m7_sdf.py $w 2>&1 | grep "^$w" | cut -c1-200
  $PY $L/m7_sdf.py $w --inp $X/m8_gate/$w.npz --out $X/m7_sdf/${w}_on_m8.npz 2>&1 | grep "^$w" | cut -c1-200
  $PY $L/m9_curvenet.py $w 2>&1 | grep "^$w" | cut -c1-200
  $PY $L/m9_curvenet.py $w --inp $X/m7_sdf/$w.npz --out $X/hybrid/${w}_A1.npz 2>&1 | grep "^$w" | cut -c1-200
  $PY $L/m5_geodesic.py $w --inp $X/hybrid/${w}_A1.npz --no-brow --out $X/hybrid/${w}_A.npz 2>&1 | grep "^$w" | cut -c1-120
  $PY $L/m3_prep.py $w > /dev/null 2>&1; /c/Users/tejas/.venvs/partfield/Scripts/python.exe $L/m3_opt.py $X/m3_diffrender/${w}_in.npz $X/m3_diffrender/${w}_p.npy 400 4.0 0.5 2>&1 | tail -1; $PY $L/m3_post.py $w $X/m3_diffrender/${w}_p.npy 2>&1 | grep "^$w"
  $PY $L/m9_curvenet.py $w --inp $X/m8_gate/$w.npz --out $X/hybrid/${w}_B1.npz 2>&1 | grep "^$w" | cut -c1-200
  $PY $L/m5_geodesic.py $w --inp $X/hybrid/${w}_B1.npz --no-brow --out $X/hybrid/${w}_B.npz 2>&1 | grep "^$w" | cut -c1-120
done
bash $L/run_core.sh base:$X/base/WHO.npz m1:$X/m1_ridge/WHO.npz m2:$X/m2_hairheight/WHO.npz m2_local:$X/m2_hairheight/WHO_local.npz \
  m4:$X/m4_facefit/WHO.npz m5:$X/m5_geodesic/WHO.npz m7:$X/m7_sdf/WHO.npz m8:$X/m8_gate/WHO.npz m9:$X/m9_curvenet/WHO.npz \
  m3:$X/m3_diffrender/WHO.npz m7_on_m8:$X/m7_sdf/WHO_on_m8.npz hybA_m7m9lash:$X/hybrid/WHO_A.npz hybB_m8m9lash:$X/hybrid/WHO_B.npz

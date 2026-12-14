#!/usr/bin/env bash
# v8 READY step 2 (r1j recipe): tilt_project into the owner's project (support enforcer on the base, 0.16 mm, gyroid
# 15 %), pauses from the export plan -> set_support (easy removal) -> verify_3mf -> check_ready (one slice each).
set -uo pipefail
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; R=projects/couple_green_saree/color_v8/ready
P=projects/couple_green_saree/models/parts_v8; T=projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf
OUT=projects/couple_green_saree/models/print_ready; mkdir -p $OUT
TP=projects/family_70th_birthday/color/tools_ac/tilt_project.py; SS=projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py
G=CoupleGreenSaree-Groom-200mm-U1-v8-tilt45-READY.3mf; B=CoupleGreenSaree-Bride-200mm-U1-v8-tilt15-READY.3mf
$PY $TP $P/couple_green_saree-v8-groom-U1.3mf $T $R/g_tilt.3mf --tilt-x -45 --pause 129.63:2 --infill-density 15% || exit 1
$PY $SS $R/g_tilt.3mf $OUT/$G || exit 1
$PY scripts/verify_3mf.py $OUT/$G
$PY scripts/check_ready.py $OUT/$G --expect 129.63:2 --out $R/slice_groom
echo GROOM_DONE
$PY $TP $P/couple_green_saree-v8-bride-U1.3mf $T $R/b_tilt.3mf --tilt-x -15 --pause 153.50:3 171.43:1 --infill-density 15% || exit 1
$PY $SS $R/b_tilt.3mf $OUT/$B || exit 1
$PY scripts/verify_3mf.py $OUT/$B
$PY scripts/check_ready.py $OUT/$B --expect 153.50:3 171.43:1 --out $R/slice_bride
echo READY_DONE

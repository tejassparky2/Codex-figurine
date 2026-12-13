#!/usr/bin/env bash
# r1j READY step 2: tilt_project (owner template, support enforcer on the base, 0.16 mm, gyroid 15 %) with the
# export's pause plan (bride: pauses 1+2 share one stop at 148.50 mm, inside both windows) -> set_support (easy
# removal) -> verify_3mf -> check_ready (one slice each, pauses + layers).
set -uo pipefail
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; R=projects/couple_green_saree/color_r1j/ready
P=projects/couple_green_saree/models/parts_r1j; T=projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf
OUT=projects/couple_green_saree/models/print_ready; mkdir -p $OUT
TP=projects/family_70th_birthday/color/tools_ac/tilt_project.py; SS=projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py
G=CoupleGreenSaree-Groom-200mm-U1-tilt45-READY.3mf; B=CoupleGreenSaree-Bride-200mm-U1-tilt25-READY.3mf
$PY $TP $P/couple_green_saree-r1j-groom-U1.3mf $T $R/g_tilt.3mf --tilt-x -45 --pause 128.22:2 --infill-density 15% || exit 1
$PY $TP $P/couple_green_saree-r1j-bride-U1.3mf $T $R/b_tilt.3mf --tilt-x -25 --pause 148.50:3 165.28:1 --infill-density 15% || exit 1
$PY $SS $R/g_tilt.3mf $OUT/$G || exit 1
$PY $SS $R/b_tilt.3mf $OUT/$B || exit 1
$PY scripts/verify_3mf.py $OUT/$G; $PY scripts/verify_3mf.py $OUT/$B
$PY scripts/check_ready.py $OUT/$G --expect 128.22:2 --out $R/slice_groom
$PY scripts/check_ready.py $OUT/$B --expect 148.50:3 165.28:1 --out $R/slice_bride
echo READY_DONE

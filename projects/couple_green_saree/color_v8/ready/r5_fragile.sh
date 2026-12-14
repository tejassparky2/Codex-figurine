#!/usr/bin/env bash
# sliced fragile gate on both v8 READY files, on the check_ready slices (the owner's settings embedded in each READY:
# tree(auto), support_on_build_plate_only=0, threshold 30, 0.16 mm); gate_ready_ref.py maps the G-code to build space.
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; R=projects/couple_green_saree/color_v8/ready; O=projects/couple_green_saree/models/print_ready
G=$O/CoupleGreenSaree-Groom-200mm-U1-v8-tilt45-STRONG-READY.3mf; B=$O/CoupleGreenSaree-Bride-200mm-U1-v8-tilt15-FIT-READY.3mf
$PY scripts/fragile_gate.py $G -o $R/fg_strong_groom_head --gcode-dir $R/strong/slice_ready --tilt-x -45 --vox 0.15 --box $(cat $R/strong/head_box_groom.txt | tail -1) --frame-labels 1 > $R/fg_strong_groom_head.log 2>&1
$PY scripts/fragile_gate.py $B -o $R/fg_bride_head --gcode-dir $R/slice_bride --tilt-x -15 --vox 0.15 --box $(cat $R/strong/head_box_bride.txt | tail -1) > $R/fg_bride_head.log 2>&1
$PY scripts/fragile_gate.py $G -o $R/fg_strong_groom_whole --gcode-dir $R/strong/slice_ready --tilt-x -45 --frame-labels 1 > $R/fg_strong_groom_whole.log 2>&1
$PY scripts/fragile_gate.py $B -o $R/fg_bride_whole --gcode-dir $R/slice_bride --tilt-x -15 > $R/fg_bride_whole.log 2>&1
echo FRAGILE_ALL_DONE

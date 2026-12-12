#!/usr/bin/env bash
# groom zones of k3_sawtooth.sh only (re-run after the g_stole_chest revert)
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/couple_green_saree/color_r1j; T=j2
run() { $PY scripts/view_sawtooth.py $J/work/$1_${T}_wf.npz --at=$2 --half $3 "--views=$4" --json $J/check/saw_$T/$5.json --marks $J/check/saw_$T/$5.png --name $5 2>&1 | grep -v "Warning\|a = op" | head -8; }
FV="0,0;30,0;-30,0;60,0;-60,0;0,35;0,-35"
run groom -7.4,-4.4,182.0 8 "$FV" groom_face
run groom -5.7,-13.3,138.9 7 "$FV" groom_hand_front
run groom 30.5,16.2,153.0 5 "180,0;150,0;-150,0;180,35" groom_hand_shoulder
echo SAW_GROOM_DONE

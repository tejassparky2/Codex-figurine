#!/usr/bin/env bash
# r1j phase 2: scripts/view_sawtooth.py (radius 0.2, min-blob 0.006, 100 px/mm defaults) on the faces and hands of
# work/<who>_<TAG>_wf.npz (working frame: yaw 0 = front).  usage: k3_sawtooth.sh TAG
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/couple_green_saree/color_r1j; T=${1:-j}
mkdir -p $J/check/saw_$T
run() { $PY scripts/view_sawtooth.py $J/work/$1_${T}_wf.npz --at=$2 --half $3 "--views=$4" --json $J/check/saw_$T/$5.json --marks $J/check/saw_$T/$5.png --name $5 2>&1 | grep -v "Warning\|a = op" | head -8; }
FV="0,0;30,0;-30,0;60,0;-60,0;0,35;0,-35"
run groom -7.4,-4.4,182.0 8 "$FV" groom_face
run groom -5.7,-13.3,138.9 7 "$FV" groom_hand_front
run groom 30.5,16.2,153.0 5 "180,0;150,0;-150,0;180,35" groom_hand_shoulder
run bride 14.3,-11.0,174.0 8 "$FV" bride_face
run bride 20.8,-21.3,109.1 7 "$FV" bride_hands
run bride -0.9,-14.1,129.5 9 "$FV" bride_arm_R
run bride 37.8,-4.6,125.8 9 "0,0;30,0;60,0;90,0;0,35" bride_arm_L
echo SAW_DONE

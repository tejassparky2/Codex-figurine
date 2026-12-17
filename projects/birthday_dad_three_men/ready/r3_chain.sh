#!/bin/bash
# bare-edge paint (edge/e5.npz) -> weld -> READY-v3 (shape = v2, paint only)
set -eo pipefail; cd /c/Users/tejas/Documents/figurines; PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/birthday_dad_three_men
$PY scripts/weld_safe.py $J/edge/e5.npz $J/ready/w6.npz --report $J/ready/w6.json
mkdir -p $J/ready/slice_v2; cp -r $J/ready/slice/. $J/ready/slice_v2/
bash $J/ready/r1_ready.sh $J/ready/w6.npz
mv $J/models/print_ready/ThreeMen-150mm-U1-tilt45-READY.3mf $J/models/print_ready/ThreeMen-150mm-U1-tilt45-READY-v3.3mf

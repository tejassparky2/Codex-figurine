#!/bin/bash
# g3 -> print file: rims + arms (s2_rims) -> paint leaks (c1_trace) -> soles -> light mesh -> jitter -> weld -> READY
set -eo pipefail; cd /c/Users/tejas/Documents/figurines; PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/birthday_dad_three_men/ready
[ -f $J/g5.npz ] || $PY $J/s2_rims.py $J/g3.npz $J/g5.npz 1.1
$PY $J/c1_trace.py $J/g5.npz $J/p2.npz $J/c1.npz
rm -f $J/s5.npz $J/d5.npz $J/e5.npz $J/w5.npz $J/w5.json
$PY scripts/fig.py soles projects/birthday_dad_three_men/JOB.yaml $J/c1.npz $J/s5.npz --cut 0.8
$PY $J/d1_light.py $J/s5.npz $J/d5.npz 2000000
$PY $J/d2_jitter.py $J/d5.npz $J/e5.npz
$PY scripts/weld_safe.py $J/e5.npz $J/w5.npz --report $J/w5.json
bash $J/r1_ready.sh $J/w5.npz
mv projects/birthday_dad_three_men/models/print_ready/ThreeMen-150mm-U1-tilt45-READY.3mf projects/birthday_dad_three_men/models/print_ready/ThreeMen-150mm-U1-tilt45-READY-v2.3mf   # v2 = strong glasses + clean edges

#!/usr/bin/env bash
# p_lady6.sh : lady v6 = v5 with flat soles (a9.npz).  Same steps as p_ready5.sh + v5/build.sh: our settings as his slicer has them, no support on the face or deep between the fingers and the biscuit
set -e -o pipefail; cd /c/Users/tejas/Documents/figurines; export PYTHONIOENCODING=utf-8; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/scarf_lady_labrador; W=$J/split8/v24/w/v6; mkdir -p $W; OUT=$W/ScarfLady-Lady-150mm-U1-upright-READY-v6.3mf
rm -f $W/a9b.npz $W/lady.npz; $P scripts/weld_apart.py $J/split8/v24/a9.npz $W/a9b.npz | tail -1; $P scripts/weld_safe.py $W/a9b.npz $W/lady.npz | tail -1 | cut -c1-200
$P scripts/fig.py export $J/JOB.yaml $W $W/lady.npz --tilt 0 --no-gate --prefix sl | grep -E "T[1-4]|PAUSE|Hand|pause"
M=$W/sl-lady-U1.3mf; PA="28.42:1 61.97:2 91.13:1 96.19:4"
$P projects/family_70th_birthday/color/tools_ac/tilt_project.py $M projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf $W/t1.3mf --tilt-x 0 --pause $PA | tail -2
$P projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py $W/t1.3mf $W/t2.3mf | tail -1 | cut -c1-200
$P projects/martial_girl_kick/ready/solid_boxes.py $W/t2.3mf $W/t3.3mf $W/lady.npz 'wrist=12,-32.7,75.8/8,-7.3,2.2/7,7,11' --infill-only
$P scripts/set_tower_back.py $W/t3.3mf $W/t4.3mf --x 15 --y 150
$P scripts/face_block.py $W/t4.3mf $W/lady.npz $OUT --box=-47,-20,-60,-24,108,131 --under=20.5,27.0,-45.2,-39,76.5,81.5
$P scripts/verify_3mf.py $OUT | tail -1; rm -rf $W/slice; $P scripts/check_ready.py $OUT --expect $PA --soles "foot 2 is her knee on the floor, both shoes are flat" --out $W/slice | tail -20 | cut -c1-220
cp $OUT $W/slice/sliced.3mf; echo CHAIN_DONE

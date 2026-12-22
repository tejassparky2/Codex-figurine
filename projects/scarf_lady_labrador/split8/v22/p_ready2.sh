#!/usr/bin/env bash
# p_ready2.sh = p_ready.sh on the leftover-paint meshes of v22 (2026-12-22): p_ready.sh lady|dog : split8 mesh -> READY file: weld -> export -> tilt (lady 0 = 4 stops, dog -45 = 0 stops) -> easy supports -> infill-only box in her outstretched wrist -> tower LEFT -> verify -> one slice -> plate map, line check, supports on the face   (2026-12-22)
set -e -o pipefail; cd /c/Users/tejas/Documents/figurines; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/scarf_lady_labrador; O=$J/split8; n=$1; W=$O/v22/w/$n; mkdir -p $W
if [ $n = lady ]; then S=$O/v22/lady_x1.npz; T=0; OUT=$J/models/print_ready/ScarfLady-Lady-150mm-U1-upright-READY-v2.3mf; else S=$O/v22/dog_x1.npz; T=-45; OUT=$J/models/print_ready/ScarfLady-Dog-150mm-U1-tilt45-READY-v2.3mf; fi
rm -f $W/$n.npz; $P scripts/weld_safe.py $S $W/$n.npz | tail -1 | cut -c1-300
$P scripts/fig.py export $J/JOB.yaml $W $W/$n.npz --tilt $T --no-gate --prefix sl | grep -E "T[1-4]|PAUSE|Hand|pause"
M=$W/sl-$n-U1.3mf; PA=$($P -c "import json; print(' '.join('%.2f:%d'%(z,h) for z,h in json.load(open('$M.placement.json'))['pauses']))"); echo pauses $PA
$P projects/family_70th_birthday/color/tools_ac/tilt_project.py $M projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf $W/t1.3mf --tilt-x $T ${PA:+--pause $PA} | tail -2
$P projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py $W/t1.3mf $W/t2.3mf | tail -1
if [ $n = lady ]; then $P projects/martial_girl_kick/ready/solid_boxes.py $W/t2.3mf $W/t3.3mf $W/$n.npz 'wrist=12,-32.7,75.8/8,-7.3,2.2/7,7,11' --infill-only; else cp $W/t2.3mf $W/t3.3mf; fi
$P scripts/set_tower_back.py $W/t3.3mf $OUT --x 15 --y 150
$P scripts/verify_3mf.py $OUT | tail -2
rm -rf $W/slice; $P scripts/check_ready.py $OUT ${PA:+--expect $PA} --out $W/slice | tail -16
cp $OUT $W/slice/sliced.3mf; $P scripts/qa/plate_map.py $W/slice/plate_1.gcode $W/plate.png | tail -2; $P scripts/qa/line_check.py $W/slice/plate_1.gcode --3mf $OUT | tail -4
$P scripts/qa/support_touch.py $W/$n.npz $W/slice/plate_1.gcode $T --png $W/touch.png | cut -c1-300
echo READY_DONE_$n

#!/usr/bin/env bash
# r9_ready.sh : mom with the new arm (arms_fix/mom7.npz, hidden fill behind the wrist) + super-glue gaps + glue pockets -> v9 file: weld -> export -> tilt -45 + pauses -> easy supports -> infill-only neck band
# -> tower LEFT -> verify -> one slice.   (2026-12-22, = r4_ready.sh + the infill-only band + set_tower_back.py)
set -e -o pipefail; cd /c/Users/tejas/Documents/figurines; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/family_four_heart; R=$J/ready; n=mom; W=$R/w9_mom; mkdir -p $W
OUT=$J/models/print_ready/Family4-Mom-150mm-U1-tilt45-READY-v9-newarm.3mf
rm -f $W/$n.npz
$P scripts/weld_safe.py $J/arms_fix/mom7.npz $W/$n.npz | tail -2
$P scripts/fig.py export $J/JOB.yaml $W $W/$n.npz --tilt -45 --no-gate --prefix f4 | grep -E "T[1-4]|PAUSE|Hand|pause"
M=$W/f4-$n-U1.3mf; PA=$($P -c "import json; print(' '.join('%.2f:%d'%(z,h) for z,h in json.load(open('$M.placement.json'))['pauses']))"); echo pauses $PA; echo $PA > $W/pauses.txt
$P projects/family_70th_birthday/color/tools_ac/tilt_project.py $M projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf $W/t1.3mf --tilt-x -45 --pause $PA | tail -3
$P projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py $W/t1.3mf $W/t2.3mf | tail -1
$P projects/martial_girl_kick/ready/solid_boxes.py $W/t2.3mf $W/t3.3mf $W/$n.npz 'arm=-7,19.5,82.5/1,0,0/8.5,10.5,14' --infill-only
$P $R/boxes.py $W/$n.npz $W/t2.3mf $n > $W/boxes.txt; cat $W/boxes.txt
$P projects/anime_elf_staff/work/tools/a22_solid_band.py $W/t3.3mf $W/t4.3mf $(sed -n 2p $W/boxes.txt)
$P -c "
import zipfile
zi=zipfile.ZipFile('$W/t4.3mf')
with zipfile.ZipFile('$W/t5.3mf','w',zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        d=zi.read(it.filename)
        if it.filename=='Metadata/layer_config_ranges.xml': d=b'\n'.join(l for l in d.split(b'\n') if b'wall_loops' not in l)
        zo.writestr(it,d)"
$P scripts/set_tower_back.py $W/t5.3mf $OUT --x 15 --y 150
$P - $OUT <<'PY'
import sys,zipfile,os
p=sys.argv[1]; zi=zipfile.ZipFile(p)
with zipfile.ZipFile(p+'.t','w',zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        d=zi.read(it.filename); zo.writestr(it,d.replace(b'value="f4-mom"',b'value="f4-mom2"') if it.filename.endswith('model_settings.config') else d)
zi.close(); os.replace(p+'.t',p)
PY
$P scripts/verify_3mf.py $OUT | tail -2
rm -rf $W/slice; $P scripts/check_ready.py $OUT --expect $PA --out $W/slice | tail -14
cp $OUT $W/slice/sliced.3mf; $P scripts/qa/plate_map.py $W/slice/plate_1.gcode $W/plate.png; $P scripts/qa/line_check.py $W/slice/plate_1.gcode --3mf $OUT | tail -3
echo R9_DONE

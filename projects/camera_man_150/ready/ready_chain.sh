#!/bin/bash
# camera man READY chain (2026-12-21): export (tilt -45, 2 pauses) -> tilt_project -> easy supports -> glasses support blockers -> infill-only
# neck band -> tower left -> verify -> check_ready -> line_check -> fragile gate.   usage: ready_chain.sh MESH.npz VERSION
set -e; cd /c/Users/tejas/Documents/figurines; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/camera_man_150; W=$J/ready/w; M=$1; VER=$2
OUT=$J/models/print_ready/CameraMan-150mm-U1-tilt45-READY-$VER.3mf; B=$(basename $M .npz)
$P scripts/fig.py export $J/JOB.yaml $W $M --tilt -45 --no-gate --prefix cm | grep -E "PAUSE|cm-"
E=$W/cm-$B-U1.3mf; PA=$($P -c "import json; print(' '.join('%.2f:%d'%(z,h) for z,h in json.load(open('$E.placement.json'))['pauses']))"); echo pauses $PA
$P projects/family_70th_birthday/color/tools_ac/tilt_project.py $E projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf $W/t1.3mf --tilt-x -45 --pause $PA | tail -1
$P projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py $W/t1.3mf $W/t2.3mf | tail -1
$P projects/family_70th_birthday/color/tools_ac/block_lens_supports.py $W/t2.3mf $W/t3.3mf --box $(cat $W/lensbox.txt) | tail -1
$P projects/anime_elf_staff/work/tools/a22_solid_band.py $W/t3.3mf $W/t4.3mf $(cat $W/band.txt) | tail -1
$P -c "
import zipfile
zi=zipfile.ZipFile('$W/t4.3mf')
with zipfile.ZipFile('$W/t5.3mf','w',zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        d=zi.read(it.filename)
        if it.filename=='Metadata/layer_config_ranges.xml': d=b'\n'.join(l for l in d.split(b'\n') if b'wall_loops' not in l)
        zo.writestr(it,d)"
$P scripts/set_tower_back.py $W/t5.3mf $OUT --x 15 --y 150
$P scripts/verify_3mf.py $OUT | tail -1
rm -rf $W/slice_$VER; $P scripts/check_ready.py $OUT --expect $PA --out $W/slice_$VER | tail -12
cp $OUT $W/slice_$VER/sliced.3mf
python scripts/qa/line_check.py $OUT | tail -1
$P scripts/fragile_gate.py $OUT -o $W/fragile_$VER --gcode-dir $W/slice_$VER --print-3mf $OUT --tilt-x -45 | tail -6

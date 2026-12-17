#!/usr/bin/env bash
# r1_ready.sh IN.npz : export -45 (enforcer on the soles) -> pauses (0 expected) -> easy supports -> solid neck band -> verify -> one slice
set -e; cd /c/Users/tejas/Documents/figurines; export PYTHONIOENCODING=utf8 PYTHONUTF8=1; PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/beach_couple_wave; R=$J/ready/print; mkdir -p $R $J/models/print_ready
OUT=$J/models/print_ready/BeachCouple-130mm-U1-tilt45-READY.3mf; cp $1 $R/beach.npz
$PY scripts/fig.py export $J/JOB.yaml $R $R/beach.npz --tilt -45 --no-gate --prefix bcw | grep -E "T[1-4]|PAUSE|Hand|hand" || true
M=$R/bcw-beach-U1.3mf; PA=$($PY -c "import json; print(' '.join('%.2f:%d'%(z,h) for z,h in json.load(open('$M.placement.json'))['pauses']))"); echo pauses $PA
$PY projects/family_70th_birthday/color/tools_ac/tilt_project.py $M projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf $R/t1.3mf --tilt-x -45 ${PA:+--pause $PA}
$PY projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py $R/t1.3mf $R/t2.3mf
BAND=$($PY -c "
import numpy as np
V=np.load('$R/beach.npz')['v']; z=.70711*(V[:,2]-V[:,1]); m=.70711*(84-3)-z.min(); print(f'{m-5:.1f}:{m+5:.1f}')"); echo band $BAND
$PY projects/anime_elf_staff/work/tools/a22_solid_band.py $R/t2.3mf $OUT $BAND
$PY scripts/verify_3mf.py $OUT; $PY scripts/check_ready.py $OUT ${PA:+--expect $PA} --out $R/slice || true; echo READY_DONE beach

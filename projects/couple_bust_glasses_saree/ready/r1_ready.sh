#!/usr/bin/env bash
# r1_ready.sh groom|bride IN.npz : export upright -> pauses -> easy supports -> lens / face blockers -> verify -> one slice
set -e; cd /c/Users/tejas/Documents/figurines; export PYTHONIOENCODING=utf8 PYTHONUTF8=1; PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/couple_bust_glasses_saree; N=$1; R=$J/ready/$N; mkdir -p $R $J/models/print_ready
OUT=$J/models/print_ready/${OUT_NAME:-CoupleBust-${N^}-130mm-U1-upright-READY.3mf}; cp $2 $R/$N.npz
$PY scripts/fig.py export $J/JOB.yaml $R $R/$N.npz --tilt 0 --no-gate --prefix bust | grep -E "T[1-4]|PAUSE|Hand|hand" || true
M=$R/bust-$N-U1.3mf; PA=$($PY -c "import json; print(' '.join('%.2f:%d'%(z,h) for z,h in json.load(open('$M.placement.json'))['pauses']))"); echo pauses $PA
$PY projects/family_70th_birthday/color/tools_ac/tilt_project.py $M projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf $R/t1.3mf --tilt-x 0 ${PA:+--pause $PA}
$PY projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py $R/t1.3mf $R/t2.3mf; F=$R/t2.3mf; k=3
while read -r b; do [ -z "$b" ] && continue; $PY $J/ready/boxes.py $R/$N.npz $F $b > $R/box.txt; $PY projects/family_70th_birthday/color/tools_ac/block_lens_supports.py $F $R/t$k.3mf --box $(cat $R/box.txt); F=$R/t$k.3mf; k=$((k+1)); done < $J/ready/blocks_$N.txt
cp $F $OUT
$PY scripts/ready_checks.py $OUT --npz $R/$N.npz --out $R ${PA:+--expect $PA} ${HEADS:+--heads "$HEADS" --as 6=4} --fragile-box $($PY $J/ready/boxes.py $R/$N.npz $F ${FBOX:-14 44 -40 0 62 96}) --touch-box face=-30,30,-60,-8,84,110 || true; echo READY_DONE $N

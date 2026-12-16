#!/usr/bin/env bash
# chain.sh PART IN.npz TAG : export -> hole blockers -> tilt -> visible blockers -> easy supports -> one slice -> beads
set -e; cd "$(dirname "$0")/../../../../.."; PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/saint_serpent_throne; W=$J/color_v3/work; k=$1; D=$W/gluesim/$3_$k; mkdir -p $D
cp $2 $D/$k.npz; $PY scripts/fig.py export $J/JOB.yaml $D $D/$k.npz --tilt -45 --no-gate --prefix saint_tseg2 > $D/export.log 2>&1
$PY $W/tseg2/block_holes.py $D/saint_tseg2-$k-U1.3mf $W/tseg2/pins.json $k > $D/holes.log 2>&1
A=""; E=""; TX=0; if [ $k = saint ]; then TX=-45; A="--pause 63.5:3"; E="--expect 63.5:3"; fi
$PY projects/family_70th_birthday/color/tools_ac/tilt_project.py $D/saint_tseg2-$k-U1.3mf projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf $D/a.3mf --turn 0 --tilt-x=$TX $A > $D/tilt.log 2>&1
if [ $k = saint ]; then $PY $W/tseg2_fast/block_visible.py $D/a.3mf $D/$k.npz $D/c.3mf saint -45 > $D/block.log 2>&1; else cp $D/a.3mf $D/c.3mf; fi
$PY projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py $D/c.3mf $D/r.3mf > $D/support.log 2>&1
$PY scripts/check_ready.py $D/r.3mf $E --out $D/slice > $D/cr.log 2>&1 || true; cp $D/r.3mf $D/slice/sliced.3mf
cd $W/gluesim/$3_$k; $PY ../beads.py ../$3_$k slice/plate_1.gcode r.3mf $k.npz > beads.log 2>&1; echo done $k; tail -6 cr.log; cat beads.log block.log 2>/dev/null

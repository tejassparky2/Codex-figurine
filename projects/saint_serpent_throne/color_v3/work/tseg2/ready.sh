#!/usr/bin/env bash
# tseg2 READY candidates: f_{saint,cobra,pot}.npz -> export (paint_color, plan at -45) -> tilt_project (owner's Orca settings, 0.16 mm, enforcer on the base) -> one check_ready slice each -> fragile gate on that slice
set -u; cd "$(dirname "$0")/../../../../.."; PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/saint_serpent_throne; W=$J/color_v3/work/tseg2; O=$J/models/parts_tseg2; S=$O/stage
T=projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf; TP=projects/family_70th_birthday/color/tools_ac/tilt_project.py; ONLY=${1:-}; [ -z "$ONLY" ] && rm -rf "$O"; mkdir -p "$S"
declare -A N=([saint]=Saint-150mm-U1-tilt45-READY [cobra]=Serpent-seat-150mm-U1-tilt45-READY [pot]=Pot-U1-upright-READY); declare -A TX=([saint]=-45 [cobra]=-45 [pot]=0)
one() { k=$1; shift; cp $W/f_$k.npz $O/$k.npz; $PY scripts/fig.py export $J/JOB.yaml $O $O/$k.npz --tilt -45 --no-gate --prefix saint_tseg2 > $O/export_$k.log 2>&1
  P=$(grep -o "PAUSE at [0-9.]* mm" $O/saint_tseg2-$k.print-notes.txt | grep -o "[0-9.]*[0-9]" | head -1); H=$(grep "PAUSE at" $O/saint_tseg2-$k.print-notes.txt | grep -o ": T[0-9]" | grep -o "[0-9]"); A=""; E=""; [ -n "$P" ] && A="--pause $P:$H" && E="--expect $P:$H"
  $PY $W/block_holes.py $O/saint_tseg2-$k-U1.3mf $W/pins.json $k > $S/holes_$k.log 2>&1
  $PY $TP $O/saint_tseg2-$k-U1.3mf $T $S/${N[$k]}.3mf --turn 0 --tilt-x ${TX[$k]} $A > $S/tilt_$k.log 2>&1
  $PY scripts/print_gate.py $O/saint_tseg2-$k-U1.3mf --tilt-x ${TX[$k]} > $S/print_gate_$k.log 2>&1; echo "exit $?" >> $S/print_gate_$k.log
  $PY scripts/verify_3mf.py $S/${N[$k]}.3mf > $S/verify_$k.log 2>&1; echo "verify exit $?" >> $S/verify_$k.log
  $PY scripts/check_ready.py $S/${N[$k]}.3mf $E --out $S/slice_$k > $S/cr_$k.log 2>&1; echo "exit $?" >> $S/cr_$k.log
  cp $S/${N[$k]}.3mf $S/slice_$k/sliced.3mf; $PY scripts/fragile_gate.py $O/$k.npz -o $W/frag/$k --gcode-dir $S/slice_$k --tilt-x ${TX[$k]} > $W/frag_$k.log 2>&1; echo "exit $?" >> $W/frag_$k.log; $PY $W/t10_marks.py $W/f_$k.npz $S/slice_$k $W/pins.json > $S/marks_$k.log 2>&1; }
if [ -n "$ONLY" ]; then rm -f $O/*$ONLY* $S/*_$ONLY.log; one $ONLY; else ( one pot; one cobra ) & one saint & wait; fi; touch $S/all.done

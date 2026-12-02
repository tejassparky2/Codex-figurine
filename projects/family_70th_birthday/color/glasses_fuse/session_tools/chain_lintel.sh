# Chain for the owner's choice "3" (2026-12-03): fragile_fix.py output -> repair -> export -> blockers -> gates.
cd /c/Users/tejas/Documents/figurines/projects/family_70th_birthday/color || exit 1
P=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
MICRO=0.0003 $P fix_parts_topology.py grandpa grandma boy 2>&1 | grep -v "pass " | grep -E "^[a-z]+:" || true
rm -f parts/grandpa.bak.npz parts/grandma.bak.npz parts/boy.bak.npz
$P tools_ac/split_pinch.py parts/grandpa.npz parts/grandma.npz parts/boy.npz | grep "now" || true
$P tools_ac/drop_micro_bodies.py parts/grandpa.npz parts/grandma.npz parts/boy.npz || true
$P export_parts.py grandpa grandma boy 2>&1 | grep -E "^wrote|pause\(s\)" || true
M=../models/parts
for p in grandpa grandma boy; do
  n=$(echo $p | sed 's/./\U&/')
  $P tools_ac/paint_blockers.py fragile_trial/$p/${p}_fixed.npz fragile_trial/$p/${p}_blockers.npy $M/Family70-$n-U1.3mf
done
for p in grandpa grandma boy; do
  n=$(echo $p | sed 's/./\U&/')
  $P ../../../scripts/print_gate.py $M/Family70-$n-U1.3mf --base --tilt-x 0 --slice > $M/Family70-$n-U1_gate.txt 2>&1 || true
  echo "$n: $(grep -E '^RESULT' $M/Family70-$n-U1_gate.txt | head -1)"; grep -E "^  FAIL" $M/Family70-$n-U1_gate.txt || true
  $P ../../../scripts/verify_3mf.py $M/Family70-$n-U1.3mf 2>&1 | grep -E "watertight|W x D|passed|FAIL" || true
done
for p in grandpa grandma boy; do
  n=$(echo $p | sed 's/./\U&/'); fl=1; [ $p = boy ] && fl=3
  $P ../../../scripts/fragile_gate.py $M/Family70-$n-U1.3mf -o fragile_trial/${p}_final --slice --frame-labels $fl > fragile_trial/${p}_final.log 2>&1
  echo "$n fragile exit $?"; tail -25 fragile_trial/${p}_final.log
done
echo CHAIN DONE

cd /c/Users/tejas/Documents/figurines/projects/family_70th_birthday/color || exit 1
P=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
MICRO=0.0003 $P fix_parts_topology.py grandpa grandma boy 2>&1 | grep -v "pass " | grep -E "^[a-z]+:" || true
rm -f parts/grandpa.bak.npz parts/grandma.bak.npz parts/boy.bak.npz
$P tools_ac/split_pinch.py parts/grandpa.npz parts/grandma.npz parts/boy.npz | grep "now" || true
$P tools_ac/drop_micro_bodies.py parts/grandpa.npz parts/grandma.npz parts/boy.npz || true
$P export_parts.py grandpa grandma boy 2>&1 | grep -E "^wrote|pause\(s\)" || true
M=../models/parts
for n in Grandpa Grandma Boy; do
  $P ../../../scripts/print_gate.py $M/Family70-$n-U1.3mf --base --tilt-x 0 --slice > $M/Family70-$n-U1_gate.txt 2>&1 || true
  echo "$n: $(grep -E '^RESULT' $M/Family70-$n-U1_gate.txt | head -1) $(grep -E 'wrong tool' $M/Family70-$n-U1_gate.txt | sed 's/.*(\(.*\))/\1/')"; grep -E "^  FAIL" $M/Family70-$n-U1_gate.txt || true
  $P ../../../scripts/verify_3mf.py $M/Family70-$n-U1.3mf 2>&1 | grep -E "watertight|W x D|passed|FAIL" || true
done

# Grandma r17 at 12 deg face up: 15 deg left the T3 gold -> silver pause a 0.05 mm window (inside 0.3 mm margins);
# 12 deg keeps the narrowest window 1.04 mm (upright 1.11). Same model as chain_r17.sh.
cd /c/Users/tejas/Documents/figurines/projects/family_70th_birthday/color || exit 1
P=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; M=../models/parts; G=../../../scripts
TILT=-12 $P export_parts.py grandma 2>&1 | grep -E "^wrote|pause|PLAN" || true
$P tools_ac/paint_blockers.py fragile_trial/grandma_browgap/grandma_fixed.npz fragile_trial/grandma_browgap/grandma_blockers.npy $M/Family70-Grandma-U1-tilt12.3mf
$P $G/print_gate.py $M/Family70-Grandma-U1-tilt12.3mf --base --tilt-x -12 --slice > $M/Family70-Grandma-U1-tilt12_gate.txt 2>&1 || true
echo "T12 gate: $(grep -E '^RESULT' $M/Family70-Grandma-U1-tilt12_gate.txt | head -1)"; grep -E "^  FAIL" $M/Family70-Grandma-U1-tilt12_gate.txt || true
$P $G/verify_3mf.py $M/Family70-Grandma-U1-tilt12.3mf 2>&1 | grep -E "watertight|W x D|passed|FAIL" | sed 's/^/T12 /' || true
$P $G/fragile_gate.py $M/Family70-Grandma-U1-tilt12.3mf -o grandma_r17/fragile_t12 --slice --tilt-x -12 --frame-labels 1 > grandma_r17/fragile_t12.log 2>&1
echo "T12 fragile exit $?"; tail -22 grandma_r17/fragile_t12.log
echo T12 CHAIN DONE

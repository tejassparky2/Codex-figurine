# Boy, STRONGER glasses (owner 2026-12-03 night, same request as grandma). Rims 1.57 -> 2.60 mm deep straight behind
# their own front silhouette (deepen_frame.py, level -y view; his head is turned ~14 deg, so the face-axis view may
# show a sliver more frame). Written beside the sent file as Family70-Boy-U1-strong.3mf; parts/boy.npz put back after.
cd /c/Users/tejas/Documents/figurines/projects/family_70th_birthday/color || exit 1
P=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; M=../models/parts; G=../../../scripts; S=glasses_strong
[ -e $S/boy_parts_now.npz ] || cp parts/boy.npz $S/boy_parts_now.npz
[ -e $S/boy_deep_try.npz ] || $P tools_ac/deepen_frame.py $S/boy_parts_now.npz $S/boy_deep_try.npz --label 3 \
    --seed 52.14 -24.23 78.63 --box 30 56 -25 -15 72 81.5
cp $S/boy_deep_try.npz parts/boy.npz
MICRO=0.0003 $P fix_parts_topology.py boy 2>&1 | grep -v "pass " | grep -E "^[a-z]+:" || true
rm -f parts/boy.bak.npz
$P tools_ac/split_pinch.py parts/boy.npz | grep "now" || true
$P tools_ac/drop_micro_bodies.py parts/boy.npz || true
SUF=-strong $P export_parts.py boy 2>&1 | grep -E "^wrote|pause|PLAN" || true
cp parts/boy.npz $S/boy_strong_parts.npz
cp $S/boy_parts_now.npz parts/boy.npz
$P tools_ac/paint_blockers.py fragile_trial/boy/boy_fixed.npz fragile_trial/boy/boy_blockers.npy $M/Family70-Boy-U1-strong.3mf
$P $G/print_gate.py $M/Family70-Boy-U1-strong.3mf --base --tilt-x 0 --slice > $M/Family70-Boy-U1-strong_gate.txt 2>&1 || true
echo "print gate: $(grep -E '^RESULT' $M/Family70-Boy-U1-strong_gate.txt | head -1)"; grep -E "^  FAIL" $M/Family70-Boy-U1-strong_gate.txt || true
$P $G/verify_3mf.py $M/Family70-Boy-U1-strong.3mf 2>&1 | grep -E "watertight|W x D|passed|FAIL" || true
# printed tilted ~45 deg face up with the owner's own support settings (grandpa project)
$P $G/fragile_gate.py $M/Family70-Boy-U1-strong.3mf -o $S/fragile_strong_boy --slice --tilt-x -45 --frame-labels 4 \
  --slice-set process.support_on_build_plate_only=0 --slice-set process.layer_height=0.16 > $S/fragile_strong_boy.log 2>&1
echo "fragile exit $?"; grep -E "FAIL #|ok   #|supports:|GATE" $S/fragile_strong_boy.log
echo CHAIN DONE

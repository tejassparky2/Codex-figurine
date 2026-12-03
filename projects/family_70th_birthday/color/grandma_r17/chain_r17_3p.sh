# Grandma r17, STRAIGHT with 3 pauses instead of 5 (owner 2026-12-03 evening: "Na let this print straight ... 1 to no
# pause let's tilt ... more then 2 pause let it print straight"). Same model (parts/grandma.npz = r17d after topology
# repair); only the head plan changes: pause_plan.assign_heads_min_pauses (branch and bound, fewest pauses) replaces
# the greedy order in export_parts.py. The 12 deg file is withdrawn to models/parts/old/.
cd /c/Users/tejas/Documents/figurines/projects/family_70th_birthday/color || exit 1
P=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; M=../models/parts; G=../../../scripts
mkdir -p $M/old
for f in $M/Family70-Grandma-U1.3mf $M/Family70-Grandma-U1.3mf.placement.json $M/Family70-Grandma-U1.plan.json $M/Family70-Grandma-U1_gate.json $M/Family70-Grandma-U1_gate.txt; do
  [ -e "$f" ] && cp "$f" "$M/old/$(basename $f).r17-5pause"; done
for f in $M/Family70-Grandma-U1-tilt12*; do [ -e "$f" ] && mv "$f" $M/old/; done
$P export_parts.py grandma 2>&1 | grep -E "^wrote|pause|PLAN" || true
$P tools_ac/paint_blockers.py fragile_trial/grandma_browgap/grandma_fixed.npz fragile_trial/grandma_browgap/grandma_blockers.npy $M/Family70-Grandma-U1.3mf
# owner's own supports (anywhere, 0.16 mm) put 6 touches on free frame under the left arm at the hinge (part
# -9.5, -13.3, 109.05): the arm is free from the hinge (y -13) to where it sits on the temple (y -10). Block that
# underside: a ~3.5 mm bridge anchored at both ends. Mirror side checked by the same gate run.
$P tools_ac/blocker_box.py $M/Family70-Grandma-U1.3mf -12.2 -8.8 -13.6 -10.0 108.6 109.3
$P $G/print_gate.py $M/Family70-Grandma-U1.3mf --base --tilt-x 0 --slice > $M/Family70-Grandma-U1_gate.txt 2>&1 || true
echo "print gate: $(grep -E '^RESULT' $M/Family70-Grandma-U1_gate.txt | head -1)"; grep -E "^  FAIL" $M/Family70-Grandma-U1_gate.txt || true
$P $G/verify_3mf.py $M/Family70-Grandma-U1.3mf 2>&1 | grep -E "watertight|W x D|passed|FAIL" || true
# glasses are black, now on T3 (gold -> black at a pause): paint slot 4. Owner's own support settings (grandpa project).
$P $G/fragile_gate.py $M/Family70-Grandma-U1.3mf -o grandma_r17/fragile_t0_3p --slice --tilt-x 0 --frame-labels 4 \
  --slice-set process.support_on_build_plate_only=0 --slice-set process.layer_height=0.16 > grandma_r17/fragile_t0_3p.log 2>&1
echo "fragile exit $?"; grep -E "FAIL #|ok   #|supports:|GATE" grandma_r17/fragile_t0_3p.log
echo CHAIN DONE

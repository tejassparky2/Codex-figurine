# Grandma, STRONGER glasses (owner 2026-12-03 night: "i want glasses to be strongest so it survives support remove and
# shipping grandpa already in printimg"). r17 rims are 1.59 mm deep; deepen_frame.py makes them 2.60 mm deep straight
# behind their own front silhouette (nothing changes in the level front view; the brow gap is kept). Same 2-stop
# straight plan. Written BESIDE the sent file as Family70-Grandma-U1-strong.3mf (experimental: owner OK on renders
# first); parts/grandma.npz is put back to r17 afterwards.
cd /c/Users/tejas/Documents/figurines/projects/family_70th_birthday/color || exit 1
P=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; M=../models/parts; G=../../../scripts; S=glasses_strong
[ -e $S/grandma_r17_parts.npz ] || cp parts/grandma.npz $S/grandma_r17_parts.npz
[ -e $S/grandma_deep.npz ] || $P tools_ac/deepen_frame.py $S/grandma_r17_parts.npz $S/grandma_deep.npz --label 1 \
    --seed -10.8 -14.2 107.5 --box -41 -6 -18 -11 99 113.5
cp $S/grandma_deep.npz parts/grandma.npz
MICRO=0.0003 $P fix_parts_topology.py grandma 2>&1 | grep -v "pass " | grep -E "^[a-z]+:" || true
rm -f parts/grandma.bak.npz
$P tools_ac/split_pinch.py parts/grandma.npz | grep "now" || true
$P tools_ac/drop_micro_bodies.py parts/grandma.npz || true
SUF=-strong $P export_parts.py grandma 2>&1 | grep -E "^wrote|pause|PLAN" || true
cp parts/grandma.npz $S/grandma_strong_parts.npz
cp $S/grandma_r17_parts.npz parts/grandma.npz
$P tools_ac/paint_blockers.py fragile_trial/grandma_browgap/grandma_fixed.npz fragile_trial/grandma_browgap/grandma_blockers.npy $M/Family70-Grandma-U1-strong.3mf
$P tools_ac/blocker_box.py $M/Family70-Grandma-U1-strong.3mf -12.2 -8.8 -13.6 -10.0 108.6 109.3
$P $G/print_gate.py $M/Family70-Grandma-U1-strong.3mf --base --tilt-x 0 --slice > $M/Family70-Grandma-U1-strong_gate.txt 2>&1 || true
echo "print gate: $(grep -E '^RESULT' $M/Family70-Grandma-U1-strong_gate.txt | head -1)"; grep -E "^  FAIL" $M/Family70-Grandma-U1-strong_gate.txt || true
$P $G/verify_3mf.py $M/Family70-Grandma-U1-strong.3mf 2>&1 | grep -E "watertight|W x D|passed|FAIL" || true
$P $G/fragile_gate.py $M/Family70-Grandma-U1-strong.3mf -o $S/fragile_strong --slice --tilt-x 0 --frame-labels 4 \
  --slice-set process.support_on_build_plate_only=0 --slice-set process.layer_height=0.16 > $S/fragile_strong.log 2>&1
echo "fragile exit $?"; grep -E "FAIL #|ok   #|supports:|GATE" $S/fragile_strong.log
echo CHAIN DONE

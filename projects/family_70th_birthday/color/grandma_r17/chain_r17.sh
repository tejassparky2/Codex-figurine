# Grandma r17 (owner 2026-12-03: "for grandma fix glass touching eyebrows fix color leaks in hair and hands";
# "can grandma be tilted and printed like grandpa?"): brow-gap glasses (fragile_fix.py --front-hidden) + left-cuff
# gold spill painted red (cuff_fix -> cuff_open 0.5 -> cuff_restore -> cuff_drip), then the shipping chain, exported
# twice: upright (current pause plan) and tilted 15 deg face up (the most tilt with a 4-head plan).
cd /c/Users/tejas/Documents/figurines/projects/family_70th_birthday/color || exit 1
P=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; M=../models/parts; G=../../../scripts
mkdir -p parts_fix3 $M/old
[ -e parts_fix3/grandma.npz ] || cp parts/grandma.npz parts_fix3/grandma.npz
for f in $M/Family70-Grandma-U1.3mf $M/Family70-Grandma-U1.3mf.placement.json $M/Family70-Grandma-U1.plan.json $M/Family70-Grandma-U1_gate.json $M/Family70-Grandma-U1_gate.txt; do
  [ -e "$f" ] && [ ! -e "$M/old/$(basename $f).fix3" ] && cp "$f" "$M/old/$(basename $f).fix3"; done
cp grandma_r17/grandma_r17d.npz parts/grandma.npz
MICRO=0.0003 $P fix_parts_topology.py grandma 2>&1 | grep -v "pass " | grep -E "^[a-z]+:" || true
rm -f parts/grandma.bak.npz
$P tools_ac/split_pinch.py parts/grandma.npz | grep "now" || true
$P tools_ac/drop_micro_bodies.py parts/grandma.npz || true
$P export_parts.py grandma 2>&1 | grep -E "^wrote|pause|PLAN" || true
TILT=-15 $P export_parts.py grandma 2>&1 | grep -E "^wrote|pause|PLAN" || true
for suf in "" "-tilt15"; do
  $P tools_ac/paint_blockers.py fragile_trial/grandma_browgap/grandma_fixed.npz fragile_trial/grandma_browgap/grandma_blockers.npy $M/Family70-Grandma-U1$suf.3mf
done
for t in 0 -15; do
  suf=""; [ $t = -15 ] && suf="-tilt15"
  $P $G/print_gate.py $M/Family70-Grandma-U1$suf.3mf --base --tilt-x $t --slice > $M/Family70-Grandma-U1${suf}_gate.txt 2>&1 || true
  echo "tilt $t: $(grep -E '^RESULT' $M/Family70-Grandma-U1${suf}_gate.txt | head -1)"; grep -E "^  FAIL" $M/Family70-Grandma-U1${suf}_gate.txt || true
  $P $G/verify_3mf.py $M/Family70-Grandma-U1$suf.3mf 2>&1 | grep -E "watertight|W x D|passed|FAIL" || true
  $P $G/fragile_gate.py $M/Family70-Grandma-U1$suf.3mf -o grandma_r17/fragile_t${t#-} --slice --tilt-x $t --frame-labels 1 > grandma_r17/fragile_t${t#-}.log 2>&1
  echo "fragile tilt $t exit $?"; tail -22 grandma_r17/fragile_t${t#-}.log
done
echo CHAIN DONE

# teal_shirt_bust: rebuild the replay-benchmark inputs from the Tripo GLB (2026-12-05, after the disk clean-up deleted
# them). Reproduces the documented chain (README.md + chain.sh as reverted to r4): printable -> texture -> face camera
# -> labels -> clean_bust (clean.npy) -> design_bust r3 -> contour split -> decal refine (dr.npz) -> collar cut ->
# protect (final) -> x130/120 (final_130). beard_trim.py stays OFF (owner reverted r5). Never touches models/print_ready/.
# Intake is re-run WITHOUT --job into intake_restore/ (JOB.lock*.yaml and intake/measure.json stay as they were).
# usage: bash color/tools/restore_inputs.sh [step]   (steps: intake printable label chain s130; default all)
set -e
P=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
REPO=/c/Users/tejas/Documents/figurines
J=$REPO/projects/teal_shirt_bust
GLB=$J/models/teal_shirt_bust_bb7caf77_retry1_textured.glb
CS=/c/Users/tejas/Documents/Codex-figurine/wedding-u1-skill/coloring/contour_split.py
STEP=${1:-all}
cd $J/color
mkdir -p r2 renders final
t() { echo "[$(date +%H:%M:%S)] $*"; }
if [ $STEP = all -o $STEP = intake ]; then
  t intake; (cd $J && $P $REPO/scripts/intake.py $GLB intake_restore --height 120 --no-mesh) || true
fi
if [ $STEP = all -o $STEP = printable ]; then
  t printable; $P tools/make_printable.py $GLB 120 1500000
  t texture; $P tools/sample_texture.py $GLB
  t facecam; $P tools/facecam.py
fi
if [ $STEP = all -o $STEP = label ]; then
  t label; $P tools/label_bust.py
fi
if [ $STEP = all -o $STEP = chain ]; then
  t chain
  $P tools/clean_bust.py
  # $P tools/beard_trim.py   # r5 "smaller beard" REVERTED by the owner
  $P tools/design_bust.py
  $P $CS printable.npz pre.npy cs.npz --t-iter 10
  $P tools/decal_refine.py cs.npz r2/face_cls.npy r2/face_id.npy dr.npz --cam -24 112 80 --win -10 -1.2 90.6 94 --win 2.2 10.4 90.9 94.3 --win -5 6 79.6 82 --levels 2 --clean-everywhere --min-mm2 0.15
  $P tools/collar_cut.py dr.npz dr2.npz
  $P tools/protect_bust.py dr2.npz final/teal_shirt_bust.npz
fi
if [ $STEP = all -o $STEP = s130 ]; then
  t s130; $P -c "import numpy as np; z = dict(np.load('final/teal_shirt_bust.npz')); z['v'] = z['v'] * (130.0 / 120.0); np.savez('final/teal_shirt_bust_130.npz', **z)"
fi
t done

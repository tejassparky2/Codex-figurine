# white_tee_jeans: rebuild the replay-benchmark inputs from the Tripo GLB (2026-12-05, after the disk clean-up deleted
# them). Reproduces the documented chain (README.md): printable -> texture -> face camera -> labels -> round 1 design
# (r1keep) -> round 2 design + grow (final) -> x130/120 (final_130). Never touches models/print_ready/.
# Intake is re-run WITHOUT --job into intake_restore/ (JOB.lock.yaml and intake/measure.json stay as they were).
# usage: bash color/tools/restore_inputs.sh [step]   (steps: intake printable label r1 r2 s130; default all)
set -e
P=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
REPO=/c/Users/tejas/Documents/figurines
J=$REPO/projects/white_tee_jeans
GLB=$J/models/white_tee_jeans_43542960_textured.glb
CS=/c/Users/tejas/Documents/Codex-figurine/wedding-u1-skill/coloring/contour_split.py
STEP=${1:-all}
cd $J/color
mkdir -p r2 renders final r1keep
t() { echo "[$(date +%H:%M:%S)] $*"; }
run_design_chain() {   # $1 = design script; $2 = yes to run grow_features (round 2)
  $P "$1"
  if [ "$2" = yes ]; then $P tools/grow_features.py; fi
  $P $CS printable.npz pre.npy cs.npz --t-iter 10
  $P tools/decal_refine.py cs.npz r2/face_cls.npy r2/face_id.npy dr.npz --cam -22 112 80 --win -11.8 -3.2 85.3 91.1 --win 3.0 12.0 84.9 90.8 --win -6.3 5.0 75.3 78.7 --levels 2 --clean-everywhere --min-mm2 0.15
  $P tools/protect_fig.py dr.npz final/white_tee_jeans.npz
}
if [ $STEP = all -o $STEP = intake ]; then
  t intake; (cd $J && $P $REPO/scripts/intake.py $GLB intake_restore --height 120 --no-mesh) || true
fi
if [ $STEP = all -o $STEP = printable ]; then
  t printable; $P tools/make_printable.py $GLB 120 1500000
  t texture; $P tools/sample_texture.py $GLB
  t facecam; $P tools/facecam.py
fi
if [ $STEP = all -o $STEP = label ]; then
  t label; $P tools/label_fig.py
fi
if [ $STEP = all -o $STEP = r1 ]; then
  # round 1 = design_fig.py as committed in 32ac097 (no brow pads), no grow_features
  t r1; git -C $REPO show 32ac097:projects/white_tee_jeans/color/tools/design_fig.py > r2/design_fig_r1.py
  run_design_chain r2/design_fig_r1.py no
  rm -f r2/design_fig_r1.py           # a copy out of git; keep the job folder free of untracked code
  cp final/white_tee_jeans.npz r1keep/white_tee_jeans.npz
fi
if [ $STEP = all -o $STEP = r2 ]; then
  t r2; run_design_chain tools/design_fig.py yes
fi
if [ $STEP = all -o $STEP = s130 ]; then
  t s130; $P -c "import numpy as np; z = dict(np.load('final/white_tee_jeans.npz')); z['v'] = z['v'] * (130.0 / 120.0); np.savez('final/white_tee_jeans_130.npz', **z)"
fi
t done

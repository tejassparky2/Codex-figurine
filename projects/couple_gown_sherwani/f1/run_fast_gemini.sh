#!/usr/bin/env bash
# F1 fast pass (Gemini lane): identical to run_fast.sh on every non-face stage, swapping ONLY the face stage
# (eyes_pixar + beard2d + decal_refine) for Gemini's automatic 5-stage 3D sculpt face tracer (scripts/face_trace.py:
# eyes, brows, teeth, beard, hairline — all 5 stages pass Round 3 Rule 1 across all 4 replay jobs).
#
#   segment_people -> label (Lab graph cut + rules) -> beard_collar (collar, earring)
#   -> whole_model (mode filter, contour split — no decal_refine) -> finalize -> colour_cleanup (cleanup.json)
#   -> face_trace (auto-RGB from printable.npz, all 5 stages)
#   -> soles 1.0 -> parts -> 130 mm -> capfill -> protect (from face_trace) -> fixtures -> export -45 -> gate -> leaks
#
# Reads arms + JOB.yaml + circles.json + declared.json READ-ONLY from the main repo when absent in this worktree;
# writes all outputs strictly inside this worktree.
# usage: bash projects/couple_gown_sherwani/f1/run_fast_gemini.sh ARM [TAG] [--no-gate]
set -euo pipefail
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
ROOT=$(pwd)
J=projects/couple_gown_sherwani
MAIN_J=/c/Users/tejas/Documents/figurines/projects/couple_gown_sherwani
A=$1; TAG=${2:-gem}; W=$J/f1/${TAG}_$A; OUT=$J/models/parts_f1_${TAG}_$A
mkdir -p "$W/views" "$W/whole" "$J/f1/renders"

# Resolve read-only job files (worktree if present, else main folder READ-ONLY)
ARM_SRC="$J/f1/arms/$A.npz"
[ -f "$ARM_SRC" ] || ARM_SRC="$MAIN_J/f1/arms/$A.npz"
JOB_YAML="$ROOT/$J/JOB.yaml"
[ -f "$JOB_YAML" ] || JOB_YAML="$MAIN_J/JOB.yaml"
CIRCLES_JSON="$ROOT/$J/circles.json"
[ -f "$CIRCLES_JSON" ] || CIRCLES_JSON="$MAIN_J/circles.json"
PALETTE_JSON="$ROOT/$J/color/palette.json"
[ -f "$PALETTE_JSON" ] || PALETTE_JSON="$MAIN_J/color/palette.json"
DECLARED_JSON="$ROOT/$J/declared.json"
[ -f "$DECLARED_JSON" ] || DECLARED_JSON="$MAIN_J/declared.json"

cp "$J/f1/chain/"*.py "$J/f1/chain/cleanup.json" "$J/f1/chain/palette.json" "$W/"
cp "$ARM_SRC" "$W/printable.npz"
: > "$W/views/face_args.txt"
# Strip old face-only hacks from the copied cleanup.json (eyes/brows/beard/teeth/hairline smooth, lash grow, catchlights)
# so face_trace.py owns the entire face stage cleanly while ALL body moves/crease_cuts/pieces/specks stay 100% identical!
"$PY" -c "
import json
p = '$W/cleanup.json'
c = json.load(open(p))
c['smooth'] = []
c['grow'] = []
c.pop('catchlights', None)
c.pop('design', None)
c['spots'] = [s for s in c.get('spots', []) if not any(w in s.get('name', '').lower() for w in ('eye', 'lash', 'brow', 'beard', 'sideburn', 'temple', 'cheek'))]
json.dump(c, open(p, 'w'), indent=1)
"
T="$ROOT/$W/times.tsv"; rm -f "$T"
# Every stage through scripts/bench.py: wall_s, cpu_s (+children), others_pct, gpu_pct, exit
step() { local name=$1; shift; "$PY" "$ROOT/scripts/bench.py" --name "$name" --tsv "$T" -- "$@"; }

step wait_ram "$PY" scripts/f1/waitfor.py --ram 3
cd "$W"
step segment "$PY" segment_people.py
step label "$PY" label.py
step beard_collar "$PY" beard.py

# Identical mode_filter + contour_split + ALLOW check to whole_model.py, skipping ONLY decal_refine (old face stage)
step whole_model "$PY" -c "
import subprocess, sys
from pathlib import Path
import numpy as np
H = Path('.').resolve()
ROOT = H.parents[3]
sys.path.insert(0, str(ROOT / 'scripts'))
from mode_filter import mode_filter
CS = ROOT.parent / 'Codex-figurine' / 'wedding-u1-skill' / 'coloring' / 'contour_split.py'
out = H / 'whole'; out.mkdir(exist_ok=True)
z = np.load(H / 'printable.npz'); V, F = z['v'].astype(float), z['f'].astype(np.int64)
lab = np.load(H / 'labels_b.npy').astype(int)
person = np.load(H / 'person.npy').astype(int)
ALLOW = np.zeros((2, 5), bool); ALLOW[0, [0, 1, 2, 3]] = True; ALLOW[1, [0, 1, 2, 3, 4]] = True
lab0 = lab.copy()
prot = np.zeros(len(F), bool)
lab = mode_filter(V, F, lab, 0.5, 0.6, 3, prot, ()).astype(int)
bad = ~ALLOW[person, lab]; lab[bad] = lab0[bad]
print(f'mode filter: {(lab != lab0).sum()} faces changed, {bad.sum()} not-allowed votes undone')
lab = lab.astype(np.uint8)
np.savez(out / 'm.npz', v=V, f=F.astype(np.int32), l=lab); np.save(out / 'm_l.npy', lab)
subprocess.run([sys.executable, str(CS), str(out / 'm.npz'), str(out / 'm_l.npy'), str(out / 'cs.npz'), '--t-iter', '10'], check=True)
cz = dict(np.load(out / 'cs.npz'))
pp_ = person[cz['parent']]; ll = np.asarray(cz['l']).astype(int)
bad = ~ALLOW[pp_, ll]; ll[bad] = lab[cz['parent'][bad]]; cz['l'] = ll.astype(np.uint8)
np.savez(out / 'cs_e.npz', **cz)
print('whole model (body only) done:', len(cz['f']), 'faces')
"

step finalize "$PY" finalize.py
step cleanup "$PY" "$ROOT/scripts/colour_cleanup.py" whole/final.npz whole/final_r2.npz --config cleanup.json \
     --person person.npy --rgb printable.npz --person-out person_r2.npy

# Swapped face stage: Gemini's 5-stage 3D sculpt face_trace.py (auto-discovers ../printable.npz['rgb']!)
step face_trace "$PY" "$ROOT/scripts/face_trace.py" whole/final_r2.npz whole/final_gt.npz \
     --palette "$PALETTE_JSON" --names skin,black,white,gold,purple --style pixar \
     --person person_r2.npy --person-order bride,groom --teeth bride \
     --stages eyes,brows,teeth,beard,hairline --report trace_report.json

step person_whole "$PY" -c "
import numpy as np
z = dict(np.load('whole/final_gt.npz'))
if 'person' not in z:
    p = np.load('person_r2.npy')
    z['person'] = p[z['parent']].astype(np.int8)
z['tparent'] = z.pop('parent')
np.savez('whole/final_p.npz', **z)"

cd "$ROOT"
step soles "$PY" scripts/fig.py soles "$JOB_YAML" "$W/whole/final_p.npz" "$W/soled.npz" --cut 1.0
step person_npy "$PY" -c "
import numpy as np; z=np.load('$W/soled.npz'); np.save('$W/person_soled.npy', z['person'].astype(np.int8))"
step parts "$PY" scripts/fig.py parts "$JOB_YAML" "$W/soled.npz" "$W/parts150" --person "$W/person_soled.npy"
step scale "$PY" scripts/f1/scale_parts.py "$W/parts150" "$W/parts130" --from 150 --to 130
step capfill "$PY" scripts/f1/cap_fill.py "$W/parts130"

# Propagate exact face_trace.py designed-feature protect mask onto 130 mm parts (never loose windows, clears cap)
step protect "$PY" -c "
import glob, numpy as np
from scipy.spatial import cKDTree
gt = np.load('$W/whole/final_gt.npz')
pr_gt = np.asarray(gt['protect'], bool)
c_pr = gt['v'][gt['f'][pr_gt]].mean(1)
tree = cKDTree(c_pr) if len(c_pr) else None
for p in sorted(glob.glob('$W/parts130/*.npz')):
    z = dict(np.load(p))
    c150 = z['v'][z['f']].mean(1) * (150.0 / 130.0); c150[:, 2] += 1.0
    m = (tree.query(c150, workers=-1)[0] < 0.08) if tree is not None else np.zeros(len(c150), bool)
    if 'cap' in z:
        m &= ~np.asarray(z['cap'], bool)
    z['protect'] = m
    np.savez(p, **z)
    print(p, 'protect', int(m.sum()))"

step fixtures_npz "$PY" scripts/circles.py check "$W/parts130/bride.npz" "$W/parts130/groom.npz" \
     --palette "$PALETTE_JSON" --circles "$CIRCLES_JSON" --report "$W/circles_npz.json" > "$W/circles_npz.txt" || true
tail -1 "$W/circles_npz.txt"

step export "$PY" scripts/fig.py export "$JOB_YAML" "$OUT" "$W/parts130/bride.npz" "$W/parts130/groom.npz" --tilt -45 --no-gate
if [ "${3:-}" != "--no-gate" ]; then
  if [ "${3:-}" = "--no-slice" ]; then
    step gate "$PY" scripts/fig.py gate "$JOB_YAML" "$OUT/couple_gown_sherwani-bride-U1.3mf" "$OUT/couple_gown_sherwani-groom-U1.3mf" \
         --npz "$W/parts130/bride.npz" "$W/parts130/groom.npz" --jobs 2 > "$OUT/gate.log" 2>&1 || true
  else
    step wait_orca "$PY" scripts/f1/waitfor.py --orca --ram 3
    step gate "$PY" scripts/fig.py gate "$JOB_YAML" "$OUT/couple_gown_sherwani-bride-U1.3mf" "$OUT/couple_gown_sherwani-groom-U1.3mf" \
         --npz "$W/parts130/bride.npz" "$W/parts130/groom.npz" --slice --jobs 2 > "$OUT/gate.log" 2>&1 || true
  fi
  tail -16 "$OUT/gate.log"
  step verify "$PY" scripts/verify_3mf.py "$OUT/couple_gown_sherwani-bride-U1.3mf" "$OUT/couple_gown_sherwani-groom-U1.3mf" > "$OUT/verify.log" 2>&1 || true
  tail -6 "$OUT/verify.log"
  echo "=== UNDECLARED LEAKS (>= 0.5 mm2, f1/leaks.py) ==="
  for pt in bride groom; do
    ac_json="$OUT/couple_gown_sherwani-${pt}-U1_autocheck.json"
    if [ -f "$ac_json" ]; then
      echo "--- $pt ---"
      "$PY" "$J/f1/leaks.py" "$ac_json" "$DECLARED_JSON" "$pt" || true
    fi
  done
fi
echo "=== TIMES ($T) ==="
cat "$T"

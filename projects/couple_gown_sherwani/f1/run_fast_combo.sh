#!/usr/bin/env bash
# COMBINE copy of run_fast_codex.sh (codex/pipeline 5f51f6a) + the Claude small-parts step after protect.
# F1 fast first pass on a decimated mesh: the couple's own automatic colour chain (color/*.py, copied to f1/chain with
# path fixes only) + the round-2 cleanup.json, then the protected crease and weld passes on the final scaled parts.  No hand step anywhere: one command, timed.
#   segment_people -> label (Lab graph cut + rules) -> beard (collar, earring) -> eyes_pixar (RULES 4.9 design)
#   -> beard2d [-> relief locks, f1/locks.json, when LOCKS=1] -> whole_model (mode filter, contour split, decal_refine) -> finalize -> colour_cleanup (cleanup.json)
#   -> soles 1.0 -> parts -> 130 mm -> fixtures -> export -45 -> gate
# usage: bash projects/couple_gown_sherwani/f1/run_fast_combo.sh ARM [TAG] [--no-gate]
#        LOCKS=1 retains the shared optional relief-lock stage (LOCKCFG selects its JSON).
#        FAST_SMOOTH=0 uses the original cleanup; COMPACT_PAINT=0 leaves the subdivisions in place.
#        FOREHEAD_GUARD=0 omits the forehead mask; REPAIR_LEAKS=1 tries projected edits.
#        REVIEW_DECLARATIONS=1 adds the opt-in F1 earring and top button review.
#        CHECK_APPROVED=1 audits the approved front with target-only edge tolerance.
#        ROUND_GARMENT=0 turns off the b0 round garment accent trace.
#        GATE_JOBS=2 runs the same checks with two workers after the 6 GB RAM guard.
#        FROM_TAG reuses the whole cleanup and its face windows from a prior run on the same arm.
set -euo pipefail
cd "$(dirname "$0")/../../.."
PY=${FIGURINE_PYTHON:-/c/Users/tejas/.venvs/e3d/Scripts/python.exe}
ROOT=$(pwd)
J=projects/couple_gown_sherwani
MAIN_JOB=${FIGURINE_PROJECT_ROOT:-/c/Users/tejas/Documents/figurines/projects}/couple_gown_sherwani
A=${1:?specify an arm such as b0 or d800}
TAG=${2:-combo}
if [[ ! $A =~ ^[a-zA-Z0-9_-]+$ || ! $TAG =~ ^[a-zA-Z0-9_-]+$ ]]; then exit 2; fi
W=$J/f1/${TAG}_$A
OUT=$W/export
JOB=$W/job/JOB.yaml
garment_default=0
if [[ $A == b0 ]]; then garment_default=1; fi
round_garment=${ROUND_GARMENT:-$garment_default}
gate_jobs=${GATE_JOBS:-1}
if [[ $gate_jobs != 1 && $gate_jobs != 2 ]]; then
  printf 'GATE_JOBS must be 1 or 2\n' >&2
  exit 2
fi
mkdir "$W"
mkdir -p "$W/views" "$W/job" "$J/f1/renders"
cp "$J"/f1/chain/*.py "$J/f1/chain/cleanup.json" "$J/f1/chain/palette.json" "$W/"
cp "$MAIN_JOB/f1/arms/$A.npz" "$W/printable.npz"
cp "$MAIN_JOB/JOB.yaml" "$MAIN_JOB/objects.json" "$MAIN_JOB/declared.json" "$W/job/"
cp "$MAIN_JOB/f1/circles_snapshot.json" "$W/job/circles.json"
CHECK_DECLARED="$W/job/declared.json"
review_flags=()
if [[ ${REVIEW_DECLARATIONS:-0} == 1 ]]; then
  CHECK_DECLARED="$W/job/reviewed_declarations.json"
  review_flags=(--autocheck-declared "$CHECK_DECLARED")
  "$PY" -c '
import json, sys
from pathlib import Path
base, extra, combo = map(Path, sys.argv[1:4])
job, review, combo_review = (json.loads(p.read_text(encoding="utf-8")) for p in (base, extra, combo))
arm = sys.argv[4]
if arm not in review["arms"]:
    raise SystemExit("the F1 feature review covers b0 and d800 only")
seen = {entry["id"] for entry in job["designed"]}
for profile in (review, combo_review):
    if arm in profile["arms"]:
        for entry in profile["designed"]:
            if entry["id"] not in seen:
                job["designed"].append(entry)
                seen.add(entry["id"])
Path(sys.argv[5]).write_text(json.dumps(job, indent=2) + "\n", encoding="utf-8")
' "$W/job/declared.json" "$J/f1/codex_reviewed_declarations.json" "$J/f1/combo_reviewed_declarations.json" "$A" "$CHECK_DECLARED"
fi
T=$ROOT/$W/times.tsv
# every stage through scripts/bench.py (coordinator 2026-12-05): wall_s, cpu_s (+children), others_pct, gpu_pct, exit
step() {
  local name=$1
  shift
  local resource=(--ram 3)
  if [[ $name == gate ]]; then
    resource+=(--orca)
    if [[ $gate_jobs == 2 ]]; then resource=(--ram 6 --orca); fi
  fi
  "$PY" "$ROOT/scripts/f1/waitfor.py" "${resource[@]}" || return
  "$PY" "$ROOT/scripts/bench.py" --name "$name" --tsv "$T" -- "$@"
}
cd $W
if [[ -n ${FROM_TAG:-} ]]; then
  if [[ ! $FROM_TAG =~ ^[a-zA-Z0-9_-]+$ ]]; then exit 2; fi
  from="$ROOT/$J/f1/${FROM_TAG}_$A"
  cmp "$from/printable.npz" printable.npz
  mkdir whole
  cp "$from/whole/final_r2.npz" whole/
  cp "$from/person_r2.npy" ./
  cp "$from/views/face_args.txt" views/
else
  step segment $PY segment_people.py
  step label $PY label.py
  step beard_collar $PY beard.py
  step eyes $PY eyes_pixar.py
  step beard2d $PY beard2d.py
  LB=labels_b.npy
  if [ "${LOCKS:-0}" = "1" ]; then      # relief locks on the face labels, before the contour split (scripts/f1/relief_lock.py)
    step locks $PY $ROOT/scripts/f1/relief_lock.py printable.npz labels_b.npy labels_lk.npy --config ${LOCKCFG:-$ROOT/$J/f1/locks.json} --person person.npy
    LB=labels_lk.npy
  fi
  step whole_model $PY whole_model.py $LB
  step finalize $PY finalize.py
  cleanup=()
  if [[ ${FAST_SMOOTH:-1} == 1 ]]; then cleanup+=(--fast-smooth); fi
  step cleanup $PY $ROOT/scripts/colour_cleanup.py whole/final.npz whole/final_r2.npz --config cleanup.json \
       --person person.npy --rgb printable.npz --person-out person_r2.npy "${cleanup[@]}"
fi
LAST=whole/final_r2.npz
if [[ ${COMPACT_PAINT:-1} == 1 ]]; then
  step compact "$PY" "$ROOT/scripts/compact_paint.py" "$LAST" whole/compact.npz
  LAST=whole/compact.npz
fi
step person_whole $PY -c "
import numpy as np; z=dict(np.load('$LAST')); p=np.load('person_r2.npy')
z['person']=p[z['parent']].astype(np.int8); z['tparent']=z.pop('parent'); np.savez('whole/final_p.npz', **z)"
cd $ROOT
step soles $PY scripts/fig.py soles "$JOB" $W/whole/final_p.npz $W/soled.npz --cut 1.0
step person_npy $PY -c "
import numpy as np; z=np.load('$W/soled.npz'); np.save('$W/person_soled.npy', z['person'].astype(np.int8))"
step parts $PY scripts/fig.py parts "$JOB" $W/soled.npz $W/parts150 --person $W/person_soled.npy
step scale $PY scripts/f1/scale_parts.py $W/parts150 $W/parts130 --from 150 --to 130
step capfill $PY scripts/f1/cap_fill.py $W/parts130     # one colour per glue cap (no fan spokes)
# autocheck never flags designed faces (npz `protect`): here the eye / mouth design windows of views/face_args.txt
step protect $PY -c "
import numpy as np, glob
t = open('$W/views/face_args.txt').read().split()
wins = [tuple(map(float, t[i + 1:i + 5])) for i, x in enumerate(t) if x == '--win']
for p in sorted(glob.glob('$W/parts130/*.npz')):
    z = dict(np.load(p)); c = z['v'][z['f']].mean(1) * 150.0 / 130.0; c[:, 2] += 1.0
    m = np.zeros(len(c), bool)
    for x0, x1, z0, z1 in wins:
        m |= (c[:, 0] >= x0) & (c[:, 0] <= x1) & (c[:, 2] >= z0) & (c[:, 2] <= z1)
    if 'cap' in z: m &= ~np.asarray(z['cap'], bool)
    z['protect'] = m; np.savez(p, **z); print(p, 'protect', int(m.sum()))"
# Claude lane (combine 2026-12-05): small parts traced on the sculpt (hands, watch, necklace, strap edge, bare right
# arm, bangles, earring; f1/claude_parts/small_parts.json) BEFORE the crease cut and weld_safe, so those clean after it.
mv "$W/parts130" "$W/parts130_pre"
step small_parts $PY $J/f1/claude_parts/small_parts.py $W/parts130_pre $W/parts130 --config $J/f1/claude_parts/small_parts.json
mkdir -p "$W/creased" "$W/repaired"
if [[ ${REPAIR_LEAKS:-0} == 1 ]]; then mkdir "$W/cleaned"; fi
weld_out="$W/repaired"
if [[ $round_garment == 1 ]]; then
  weld_out="$W/welded"
  mkdir "$weld_out"
fi
for part in bride groom; do
  if [[ ${FOREHEAD_GUARD:-1} == 1 ]]; then
    step "protect_forehead_${part}" "$PY" scripts/fast_forehead_mask.py "$W/parts130/$part.npz" "$W/views/face_args.txt" \
         "$W/creased/${part}.protect.npy" --scale 0.8666666666666667 --sole-cut 1.0
  fi
  spor=()
  if [[ -f "$W/creased/${part}.protect.npy" ]]; then spor=(--or "$W/creased/${part}.protect.npy"); fi
  mask="$W/creased/${part}.sp_protect.npy"
  step "sp_protect_${part}" "$PY" "$J/f1/claude_parts/sp_protect.py" "$W/parts130_pre/$part.npz" \
       "$W/parts130/$part.npz" "$mask" "${spor[@]}"
  decided=(--decided "$mask")
  step "crease_${part}" "$PY" scripts/crease_cut.py "$W/parts130/$part.npz" "$W/creased/$part.npz" --band-mm 0.40 "${decided[@]}"
  part_input="$W/creased/$part.npz"
  if [[ ${REPAIR_LEAKS:-0} == 1 ]]; then
    step "leaks_${part}" "$PY" scripts/guarded_leaks.py "$part_input" "$W/cleaned/$part.npz" \
       --palette "$MAIN_JOB/color/palette.json" --declared "$CHECK_DECLARED" --report "$W/cleaned/$part.json" "${decided[@]}"
    part_input="$W/cleaned/$part.npz"
  fi
  step "weld_${part}" "$PY" scripts/weld_safe.py "$part_input" "$weld_out/$part.npz"
  if [[ $round_garment == 1 ]]; then
    step "garment_${part}" "$PY" scripts/clothes_relief_cut.py "$weld_out/$part.npz" "$W/repaired/$part.npz" \
         --roles docs/experiments/clothes_roles.json --job couple_gown_sherwani \
         --trace-round --guard-components --require-safe --report "$W/repaired/$part.garment.json" "${decided[@]}"
  fi
done
step fixtures_npz "$PY" scripts/circles.py check "$W/repaired/bride.npz" "$W/repaired/groom.npz" --palette "$MAIN_JOB/color/palette.json" \
     --circles "$W/job/circles.json" --report "$W/circles_npz.json" > "$W/circles_npz.txt" || test -s "$W/circles_npz.json"
tail -1 $W/circles_npz.txt
step export $PY scripts/fig.py export "$JOB" $OUT $W/repaired/bride.npz $W/repaired/groom.npz --tilt -45 --no-gate
if [ "${3:-}" != "--no-gate" ]; then
  step gate $PY scripts/fig.py gate "$JOB" $OUT/couple_gown_sherwani-bride-U1.3mf $OUT/couple_gown_sherwani-groom-U1.3mf \
       --npz $W/repaired/bride.npz $W/repaired/groom.npz --slice --jobs "$gate_jobs" --report $OUT/gate.json "${review_flags[@]}" > $OUT/gate.log 2>&1 || test -s "$OUT/gate.json"
  tail -12 $OUT/gate.log
  step verify $PY scripts/verify_3mf.py $OUT/couple_gown_sherwani-bride-U1.3mf $OUT/couple_gown_sherwani-groom-U1.3mf > $OUT/verify.log 2>&1 || true
  tail -6 $OUT/verify.log
fi

if [[ ${CHECK_APPROVED:-${REVIEW_DECLARATIONS:-0}} == 1 ]]; then
  step approval_model "$PY" -c '
import sys
from pathlib import Path
import numpy as np
root, work, palette = map(Path, sys.argv[1:])
sys.path.insert(0, str(root / "scripts"))
from edge_gallery import load
V, F, L = load([work / "repaired/bride.npz", work / "repaired/groom.npz"], palette)
np.savez(work / "approval_input.npz", v=V, f=F)
np.save(work / "approval_labels.npy", L)
' "$ROOT" "$W" "$MAIN_JOB/color/palette.json"
  ARTPALETTE=$("$PY" -c '
import sys
from pathlib import Path
sys.path.insert(0, "scripts")
from replay_colouring import model
print(",".join(model.read_palette(Path(sys.argv[1]))))
' "$MAIN_JOB/color/palette.json")
  step approved_art "$PY" scripts/approved_match.py \
    --checker "$ROOT/../Codex-figurine/wedding-u1-skill/coloring/approved_match.py" "$W/approval_input.npz" "$W/approval" \
    --approved "$MAIN_JOB/approved/couple_v2.png@0" --labels "$W/approval_labels.npy" --palette "$ARTPALETTE" > "$W/approval.log" 2>&1 \
    || { test -s "$W/approval/gate.txt" && test -s "$W/approval/view1/edge_audit.json"; }
fi

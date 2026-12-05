#!/usr/bin/env bash
# COPY of f1/run_fast.sh (Claude lane, 2026-12-05) with ONE added step after `protect`: the small-parts stage
# (claude_parts/small_parts.py: hands, watch, necklace, strap edge, bare right arm + hand, bangles, earring, traced on
# the sculpt; config claude_parts/small_parts.json).  Its own work dir (TAG default fastclaude) and export dir
# (claude_parts/out/<TAG>_<ARM>/export), so fast_b0 and models/ are never touched.
#   usage: bash projects/couple_gown_sherwani/f1/claude_parts/run_fast_claude.sh ARM [TAG] [--no-gate]
# Original header:
# F1 fast first pass on a decimated mesh: the couple's own automatic colour chain (color/*.py, copied to f1/chain with
# path fixes only) + the round-2 cleanup.json, then the normal tail.  No hand step anywhere: one command, timed.
#   segment_people -> label (Lab graph cut + rules) -> beard (collar, earring) -> eyes_pixar (RULES 4.9 design)
#   -> beard2d [-> relief locks, f1/locks.json, when LOCKS=1] -> whole_model (mode filter, contour split, decal_refine) -> finalize -> colour_cleanup (cleanup.json)
#   -> soles 1.0 -> parts -> 130 mm -> fixtures -> export -45 -> gate
# usage: bash projects/couple_gown_sherwani/f1/run_fast.sh ARM [TAG] [--no-gate]     (ARM = f1/arms/ARM.npz)
#        env LOCKS=1 runs the relief locks, LOCKCFG=path picks their config (default f1/locks.json)
set -euo pipefail
cd "$(dirname "$0")/../../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
ROOT=$(pwd)
J=projects/couple_gown_sherwani
A=$1; TAG=${2:-fastclaude}; W=$J/f1/${TAG}_$A; OUT=$J/f1/claude_parts/out/${TAG}_$A/export
mkdir -p $OUT
mkdir -p $W/views $J/f1/renders
cp $J/f1/chain/*.py $J/f1/chain/cleanup.json $J/f1/chain/palette.json $W/
cp $J/f1/arms/$A.npz $W/printable.npz
T=$ROOT/$W/times.tsv; rm -f $T
# every stage through scripts/bench.py (coordinator 2026-12-05): wall_s, cpu_s (+children), others_pct, gpu_pct, exit
step() { local name=$1; shift; $PY $ROOT/scripts/bench.py --name "$name" --tsv $T -- "$@"; }
step wait_ram $PY scripts/f1/waitfor.py --ram 3
cd $W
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
step cleanup $PY $ROOT/scripts/colour_cleanup.py whole/final.npz whole/final_r2.npz --config cleanup.json \
     --person person.npy --rgb printable.npz --person-out person_r2.npy
LAST=whole/final_r2.npz
step person_whole $PY -c "
import numpy as np; z=dict(np.load('$LAST')); p=np.load('person_r2.npy')
z['person']=p[z['parent']].astype(np.int8); z['tparent']=z.pop('parent'); np.savez('whole/final_p.npz', **z)"
cd $ROOT
step soles $PY scripts/fig.py soles $J/JOB.yaml $W/whole/final_p.npz $W/soled.npz --cut 1.0
step person_npy $PY -c "
import numpy as np; z=np.load('$W/soled.npz'); np.save('$W/person_soled.npy', z['person'].astype(np.int8))"
step parts $PY scripts/fig.py parts $J/JOB.yaml $W/soled.npz $W/parts150 --person $W/person_soled.npy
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
# small parts on the sculpt (Claude lane): parts130 -> parts130_pre (kept) -> parts130
rm -rf $W/parts130_pre; mv $W/parts130 $W/parts130_pre
step small_parts $PY $J/f1/claude_parts/small_parts.py $W/parts130_pre $W/parts130 --config $J/f1/claude_parts/small_parts.json
step fixtures_npz $PY scripts/circles.py check $W/parts130/bride.npz $W/parts130/groom.npz --palette $J/color/palette.json \
     --circles $J/circles.json --report $W/circles_npz.json > $W/circles_npz.txt || true
tail -1 $W/circles_npz.txt
step export $PY scripts/fig.py export $J/JOB.yaml $OUT $W/parts130/bride.npz $W/parts130/groom.npz --tilt -45 --no-gate
if [ "${3:-}" != "--no-gate" ]; then
  step wait_orca $PY scripts/f1/waitfor.py --orca --ram 3
  step gate $PY scripts/fig.py gate $J/JOB.yaml $OUT/couple_gown_sherwani-bride-U1.3mf $OUT/couple_gown_sherwani-groom-U1.3mf \
       --npz $W/parts130/bride.npz $W/parts130/groom.npz --slice --jobs 2 > $OUT/gate.log 2>&1 || true
  tail -12 $OUT/gate.log
  step verify $PY scripts/verify_3mf.py $OUT/couple_gown_sherwani-bride-U1.3mf $OUT/couple_gown_sherwani-groom-U1.3mf > $OUT/verify.log 2>&1 || true
  tail -6 $OUT/verify.log
fi

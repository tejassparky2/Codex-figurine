#!/usr/bin/env bash
# F1 optional: Gemini's face_trace.py (branch gemini/pipeline, worktree ../figurines-gemini, run READ-ONLY from there)
# for EYES + TEETH only, on a fast-pass whole model (after our own colour chain), then the same tail as run_fast.sh.
# usage: bash projects/couple_gown_sherwani/f1/run_gemini.sh ARM [SRC_TAG]     (reads f1/<SRC_TAG>_<ARM>/)
set -euo pipefail
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
ROOT=$(pwd); GEM=/c/Users/tejas/Documents/figurines-gemini/scripts/face_trace.py
J=projects/couple_gown_sherwani
A=$1; ST=${2:-fast}; S=$J/f1/${ST}_$A; W=$J/f1/gem_$A; OUT=$J/models/parts_f1_gem_$A
mkdir -p $W/whole
T=$ROOT/$W/times.tsv; : > $T
step() { local name=$1; shift; local t0=$(date +%s.%N); "$@"; local t1=$(date +%s.%N); \
         awk -v n="$name" -v a="$t0" -v b="$t1" 'BEGIN{printf "%s\t%.1f\n", n, b-a}' | tee -a $T; }
step wait_ram $PY scripts/f1/waitfor.py --ram 4
$PY -c "import numpy as np; np.save('$W/rgb.npy', np.load('$S/printable.npz')['rgb'][np.load('$S/whole/final_r2.npz')['parent']])"
step face_trace $PY $GEM $S/whole/final_r2.npz $W/whole/final_gt.npz --palette $J/color/palette.json \
     --names skin,black,white,gold,purple --style pixar --person $S/person_r2.npy --person-order bride,groom \
     --teeth bride --rgb $W/rgb.npy --stages eyes,teeth --report $W/trace_report.json
step person_whole $PY -c "
import numpy as np; z=dict(np.load('$W/whole/final_gt.npz')); p=np.load('$S/person_r2.npy')
z['person']=p[z['parent']].astype(np.int8); z['tparent']=z.pop('parent'); z.pop('protect', None); np.savez('$W/whole/final_p.npz', **z)"
step soles $PY scripts/fig.py soles $J/JOB.yaml $W/whole/final_p.npz $W/soled.npz --cut 1.0
step person_npy $PY -c "
import numpy as np; z=np.load('$W/soled.npz'); np.save('$W/person_soled.npy', z['person'].astype(np.int8))"
step parts $PY scripts/fig.py parts $J/JOB.yaml $W/soled.npz $W/parts150 --person $W/person_soled.npy
step scale $PY scripts/f1/scale_parts.py $W/parts150 $W/parts130 --from 150 --to 130
step capfill $PY scripts/f1/cap_fill.py $W/parts130
cp $S/views/face_args.txt $W/face_args.txt
step protect $PY -c "
import numpy as np, glob
t = open('$W/face_args.txt').read().split()
wins = [tuple(map(float, t[i + 1:i + 5])) for i, x in enumerate(t) if x == '--win']
for p in sorted(glob.glob('$W/parts130/*.npz')):
    z = dict(np.load(p)); c = z['v'][z['f']].mean(1) * 150.0 / 130.0; c[:, 2] += 1.0
    m = np.zeros(len(c), bool)
    for x0, x1, z0, z1 in wins:
        m |= (c[:, 0] >= x0) & (c[:, 0] <= x1) & (c[:, 2] >= z0) & (c[:, 2] <= z1)
    if 'cap' in z: m &= ~np.asarray(z['cap'], bool)
    z['protect'] = m; np.savez(p, **z); print(p, 'protect', int(m.sum()))"
step fixtures_npz $PY scripts/circles.py check $W/parts130/bride.npz $W/parts130/groom.npz --palette $J/color/palette.json \
     --circles $J/f1/circles_snapshot.json --report $W/circles_npz.json > $W/circles_npz.txt || true
grep "fixtures pass" $W/circles_npz.txt

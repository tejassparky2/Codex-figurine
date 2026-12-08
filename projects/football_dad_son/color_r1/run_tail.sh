#!/usr/bin/env bash
# color_r1 tail (saree run_r1.sh / run_tail.sh adapted, one piece): compact_paint -> soles 1.0 -> microedge ->
# crease cut (protected designs) -> weld_safe -> microedge 3e-4 + split_pinch + drop_micro_bodies (PROVEN C10)
# -> turn -15 baked in -> export tilt -45.  Each stage timed (scripts/bench.py -> times.tsv).
# usage (repo root): bash projects/football_dad_son/color_r1/run_tail.sh [FROM]   FROM = compact|crease|export
set -euo pipefail
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
C=projects/football_dad_son/color_r1; W=$C/work; J=projects/football_dad_son/JOB.yaml
OUT=projects/football_dad_son/models/parts_r1; T=$C/times.tsv; TURN=${TURN:--15}
FROM=${1:-compact}; go=0
run() { [[ $1 == "$FROM" ]] && go=1; [[ $go == 1 ]]; }
step() { local name=$1; shift; "$PY" scripts/bench.py --name "$name" --tsv "$T" -- "$@"; }
TA=projects/family_70th_birthday/color/tools_ac
if run compact; then
  rm -f $W/compact.npz $W/final_p.npz $W/soled.npz
  step compact "$PY" scripts/compact_paint.py $W/clean.npz $W/compact.npz
  "$PY" -c "
import numpy as np; z=dict(np.load('$W/compact.npz')); z['tparent']=z.pop('parent'); np.savez('$W/final_p.npz', **z); print({k: z[k].shape for k in z})"
  step soles "$PY" scripts/fig.py soles $J $W/final_p.npz $W/soled.npz --cut 1.0 || test -s $W/soled.npz
  step microedge "$PY" $C/s7_microedge.py $W/soled.npz $W/soled_m.npz 1.5e-4 && mv -f $W/soled_m.npz $W/soled.npz
fi
if run crease; then
  mkdir -p $C/creased $C/welded
  # decided = protect DILATED 1.0 mm (2026-12-08: the crease cut grew the protected boy crescent into the unprotected
  # lip skin next to it, down to the lower-teeth outline; designed edges must not move)
  "$PY" -c "
import numpy as np; from scipy.spatial import cKDTree
z=np.load('$W/soled.npz'); V=z['v'].astype(float); F=z['f']; p=z['protect'].astype(bool); c=V[F].mean(1)
d,_=cKDTree(c[p]).query(c, distance_upper_bound=1.0); m=p|np.isfinite(d)
np.save('$C/creased/whole.protect.npy', m); np.save('$C/creased/whole.person.npy', z['person'].astype(np.int8)); print('protect', int(p.sum()), 'decided (dilated 1 mm)', int(m.sum()))"
  rm -f $C/creased/whole.npz $C/welded/whole.w.npz $C/welded/whole.npz
  step crease "$PY" scripts/crease_cut.py $W/soled.npz $C/creased/whole.npz --band-mm 0.40 --decided $C/creased/whole.protect.npy --person $C/creased/whole.person.npy
  step weld "$PY" scripts/weld_safe.py $C/creased/whole.npz $C/welded/whole.w.npz
  step micro "$PY" $C/s7_microedge.py $C/welded/whole.w.npz $C/welded/whole.npz 3e-4
  "$PY" $TA/split_pinch.py $C/welded/whole.npz
  "$PY" $TA/drop_micro_bodies.py $C/welded/whole.npz
fi
if run export; then
  mkdir -p $C/turned $OUT
  "$PY" -c "
import numpy as np
z = dict(np.load('$C/welded/whole.npz')); t = float('$TURN'); c, s = np.cos(np.radians(t)), np.sin(np.radians(t))
z['v'] = (np.asarray(z['v'], float) @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])).astype(z['v'].dtype)
np.savez('$C/turned/football_dad_son.npz', **z); print('turned', t, len(z['f']), 'faces')"
  step export "$PY" scripts/fig.py export $J $OUT $C/turned/football_dad_son.npz --tilt -45 --no-gate --prefix football_dad_son-r1
  ls -la $OUT
fi

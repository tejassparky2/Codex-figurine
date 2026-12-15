#!/usr/bin/env bash
# couple_bust_glasses_saree colour round 2 (owner 2026-12-15: "Split it, brush gold by hand and fix color leaks and uncolored edges").
# RENDERS ONLY (no READY, no slice).  From the repo root:  bash projects/couple_bust_glasses_saree/color_r2/run_r2.sh
set -euo pipefail
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/couple_bust_glasses_saree; R1=$J/color_r1/work; C=$J/color_r2; T=$C/tools; W=$C/work
PAL="skin=#E6BAA8,black=#0E0E10,white=#FFFFFF,brown=#8D4931,purple=#854C83,orange=#D67842,gold=#EFC13A,red=#BB1D11"
PALH="#E6BAA8,#0E0E10,#FFFFFF,#8D4931,#854C83,#D67842,#EFC13A,#BB1D11"
wf() { "$PY" scripts/f1/waitfor.py --ram 3 > /dev/null; }
# 1 person split (graph cut along the contact creases); adjacency cache for the fixes
"$PY" $T/s1_person.py $R1/bust_r1.npz $W/seg
"$PY" -c "import sys; sys.path.insert(0,'scripts'); import numpy as np, meshops; z=np.load('$R1/bust_r1.npz'); fa,fb,_=meshops.face_adjacency(z['f'].astype(np.int64), len(z['v'])); np.savez('$W/adj.npz', fa=fa, fb=fb)"
# 2 paint fixes on the whole (her back, small brown leaks, palm gold, bangle parts; the nose attempt is disabled), hem crease snap
"$PY" $T/s2_fix.py $R1/bust_r1.npz $W/seg/person.npy $W/f2.npz
"$PY" -c "import numpy as np; z=np.load('$W/f2.npz'); np.save('$W/person_f2.npy', z['person'].astype(np.int8))"
wf; "$PY" scripts/colour_cleanup.py $W/f2.npz $W/c3.npz --config $W/cleanup_r2.json --person $W/person_f2.npy
"$PY" -c "
import numpy as np; from scipy.spatial import cKDTree
z=dict(np.load('$W/c3.npz')); V=z['v']; F=z['f']; L=z['l'].copy(); P=z['person']; c=V[F].mean(1)
bad=(P==0)&(L==6); ok=np.flatnonzero((P==0)&(L!=6)); _,j=cKDTree(c[ok]).query(c[bad]); L[bad]=L[ok[j]]; z['l']=L; np.savez('$W/c4.npz', **z)"
"$PY" $T/s5_bangles.py $W/c4.npz $W/c5.npz                       # CUT_FRAC 0.6 (0.45 + full stack REJECTED: gold on the wrist)
"$PY" -c "import numpy as np; z=np.load('$W/c3.npz'); np.save('$W/person_c3.npy', z['person'].astype(np.int8))"
# 3 split + caps, paint onto the parts (glue faces = nearest visible colour; gold -> purple + brush_gold)
wf; "$PY" scripts/fig.py parts $J/JOB.yaml $W/c4.npz $C/parts --person $W/person_c3.npy --names groom,bride --no-sole-check
"$PY" scripts/f1/cap_fill.py $C/parts
"$PY" $T/s6_parts.py $W/c5.npz $C/parts
# 4 glue fit: bride minus groom (caps recessed 0.04), largest body; then the designed back sleeve end
wf; "$PY" $T/s7_fit.py $C/parts
"$PY" scripts/qa/glue_fit.py $C/parts/groom.npz $C/parts/bride.npz --names groom,bride --json $W/glue_fit2.json
"$PY" $T/s8_sleeves.py $C/parts/bride.npz $W/bride_s8.npz && cp $W/bride_s8.npz $C/parts/bride.npz
# 4b jhumka spill onto the neck: crease snap skin|purple in the jhumka box, then brush_gold = jhumka faces kept or gained
"$PY" -c "import numpy as np; z=np.load('$C/parts/bride.npz'); np.save('$W/bride_person0.npy', np.zeros(len(z['f']), np.int8))"
"$PY" scripts/colour_cleanup.py $C/parts/bride.npz $W/bride_j.npz --config $W/cleanup_jhumka.json --person $W/bride_person0.npy
"$PY" -c "
import numpy as np
a=np.load('$C/parts/bride.npz'); z=dict(np.load('$W/bride_j.npz')); L0=a['l']; L=z['l']; bg0=a['brush_gold']
z['cap']=a['cap']; z['brush_gold']=(bg0&(L==4))|((L0==0)&(L==4)); np.savez('$W/bride_j.npz', **z); np.savez('$C/parts/bride.npz', **z)"
# 4c groom: autocheck islands only (face box + caps protected): brown kurta patches in his hair/sideburn -> black
"$PY" -c "
import numpy as np; z=np.load('$C/parts/groom.npz'); c=z['v'][z['f']].mean(1)
face=(c[:,0]>-36)&(c[:,0]<3)&(c[:,1]<-1)&(c[:,2]>84)&(c[:,2]<110); np.save('$W/groom_protect_fix.npy', face|z['cap'].astype(bool))"
wf; "$PY" scripts/autocheck.py $C/parts/groom.npz --palette $W/palette.json --protect $W/groom_protect_fix.npy --kinds island --rounds 2 --fix $W/groom_ac.npz --report $W/autocheck_groom_fix.json || true
"$PY" -c "
import numpy as np; a=dict(np.load('$C/parts/groom.npz')); a['l']=np.load('$W/groom_ac.npz')['l']; np.savez('$C/parts/groom.npz', **a)"
# (the same islands-only fix on the bride was REJECTED: purple spikes on the neck behind the jhumka drops)
# 5 plans, gold list + map, renders, gates
"$PY" $T/s3_plan.py $C/parts/groom.npz; "$PY" $T/s3_plan.py $C/parts/bride.npz
"$PY" $T/s4_gold.py $C/parts/bride.npz $W/gold_areas.json $C/renders/r2_gold_map.jpg
"$PY" $T/r2_renders.py $R1/bust_r1.npz parts $C/parts/groom.npz $C/parts/bride.npz $C/renders
for p in groom bride; do wf; "$PY" scripts/clay_check.py $C/parts/$p.npz $W/clay_$p --palette "$PALH" || true
  "$PY" -c "import numpy as np; z=np.load('$C/parts/$p.npz'); np.save('$W/${p}_cap.npy', z['cap'].astype(bool))"
  "$PY" scripts/autocheck.py $C/parts/$p.npz --palette $W/palette.json --protect $W/${p}_cap.npy --report $W/autocheck_$p.json --sheet $W/autocheck_$p.jpg || true; done
"$PY" scripts/qa/bump_gate.py $C/parts/bride.npz --palette "$PAL" --out $W/bump_bride.json || true

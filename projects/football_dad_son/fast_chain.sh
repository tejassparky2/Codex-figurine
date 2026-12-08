#!/usr/bin/env bash
# football_dad_son FAST CHAIN (owner 2026-12-08: "Our previous pipeline was quick it was doing full model in 20 minutes",
# agreed "Yes let's try this", then "now run on this as i agredd").
# ONE script, NO agent: Tripo GLB -> decimate -> labels -> designed faces -> body/ball/watches -> cleanup -> csmooth ->
# compact/soles/crease/weld -> autofix -> hair-edge spots -> islands/cuff -> r1b clay edits (beard, fringe, teeth, brows,
# sideburns, hairline) -> leak pass -> export -> gate (no slice) -> READY -> ONE slice (check_ready).
# Every stage is the exact script the r1/r1b rounds proved (copied into $F with the paths rewritten, so the approved
# files in color_r1/ color_r1b/ are never touched). Each stage is timed into $F/times.tsv (scripts/bench.py).
# The agent is only for NEW owner circles: each fix becomes one more script in this list.
# usage (repo root): bash projects/football_dad_son/fast_chain.sh [FROM_STAGE]
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/football_dad_son; JOB=$J/JOB.yaml; F=$J/fast; W=$F/work; K=$F/check
OUT=$J/models/parts_fast; R=$J/models/print_ready_fast; TA=projects/family_70th_birthday/color/tools_ac
GLB=$J/models/football_h35.glb; TURN=-15; PAUSES="130.36:2 144.78:3"
FROM=${1:-prep}; go=0
at() { [[ $1 == "$FROM" ]] && go=1; [[ $go == 1 ]]; }
T0=$(date +%s)
step() { local name=$1; shift; echo "== $name ($(( $(date +%s) - T0 )) s)"; "$PY" scripts/bench.py --name "$name" --tsv $F/times.tsv -- "$@"; }

if at prep; then   # copy the proven stage scripts, rewrite their paths to $F
  rm -rf $F; mkdir -p $W $K $F/face $F/renders $OUT $R
  cp $J/color_r1/*.py $F/; cp $J/color_r1/face/*.py $F/face/ 2>/dev/null || true; cp $J/color_r1b/b*.py $F/
  sed -i -e 's#football_dad_son/color_r1b#football_dad_son/fast#g' -e 's#football_dad_son/color_r1#football_dad_son/fast#g' $F/*.py $F/face/*.py
  cp $J/color_r1/work/cleanup.json $W/       # colour_cleanup config of r1 (per-job knobs)
fi
if at mesh; then
  step decimate "$PY" scripts/f1/decimate.py $GLB $W/e2e-4.npz --max-error 2e-4 --print-height 180 --height 180 --samples 4 > $K/decimate.log
  step lab "$PY" -c "
import numpy as np; from skimage.color import rgb2lab
z=np.load('$W/e2e-4.npz'); np.save('$W/face_lab.npy', rgb2lab(z['rgb'][None].astype(float)/255)[0].astype(np.float32))"
  step frames "$PY" -c "
import json, numpy as np
m=json.load(open('$J/intake/measure.json'))['heads']['person1']; el=np.array(m['eye_l']['iris']); er=np.array(m['eye_r']['iris'])
json.dump({'person1':{'origin':((el+er)/2).tolist(),'right':m['right'],'up':m['up'],'normal':m['normal'],
  'interocular_mm':float(np.linalg.norm(er-el)),'eye_l_3d':el.tolist(),'eye_r_3d':er.tolist()}}, open('$W/frames.json','w'), indent=1)"
fi
if at labels; then
  step s0_person "$PY" $F/s0_person.py
  step s1_label "$PY" $F/s1_label.py > $K/s1.log
  step s2_whole "$PY" $F/s2_whole.py > $K/s2.log
  step face_trace "$PY" scripts/face_trace.py $W/cs.npz $W/ft.npz --palette "#E6BAA8,#0E0E10,#FFFFFF,#01387B,#F9A800" \
    --names skin,black,white,blue,orange --style semi_real --person $W/cs_person.npy --person-order person1,person2 \
    --rgb $W/cs_rgb.npy --frames $W/frames.json --stages brows,beard,hairline --report $W/ft_report.json > $K/ft.log 2>&1
  step s3_faces "$PY" $F/s3_faces.py $W/ft.npz $W/faces.npz > $K/s3.log 2>&1
  step s5_body "$PY" $F/s5_body.py $W/faces.npz $W/body.npz > $K/s5.log 2>&1
fi
if at mid; then   # = color_r1/run_mid.sh
  step s5b_ball "$PY" $F/s5b_ball.py $W/body.npz $W/body_b.npz > $K/s5b.log
  "$PY" -c "import numpy as np; z=np.load('$W/body_b.npz'); np.save('$W/body_person.npy', z['person'])"
  step cleanup "$PY" scripts/colour_cleanup.py $W/body_b.npz $W/clean_raw.npz --config $W/cleanup.json --person $W/body_person.npy --fast-smooth > $K/cleanup.log
  step s6b_restore "$PY" $F/s6b_restore.py $W/body_b.npz $W/clean_raw.npz $W/clean_pre_cs.npz > $K/s6b.log
  step s8_csmooth "$PY" $F/s8_csmooth.py $W/clean_pre_cs.npz $W/clean_cs.npz > $K/s8.log
  step s3c_mouth "$PY" $F/s3c_mouth.py $W/clean_cs.npz $W/clean.npz > $K/s3c.log
fi
if at tail; then  # = color_r1/run_tail.sh (compact -> soles -> crease -> weld -> micro), turn baked
  step compact "$PY" scripts/compact_paint.py $W/clean.npz $W/compact.npz > $K/compact.log
  "$PY" -c "
import numpy as np; z=dict(np.load('$W/compact.npz')); z['tparent']=z.pop('parent'); np.savez('$W/final_p.npz', **z)"
  step soles "$PY" scripts/fig.py soles $JOB $W/final_p.npz $W/soled.npz --cut 1.0 > $K/soles.log || test -s $W/soled.npz
  step microedge "$PY" $F/s7_microedge.py $W/soled.npz $W/soled_m.npz 1.5e-4 > /dev/null && mv -f $W/soled_m.npz $W/soled.npz
  "$PY" -c "
import numpy as np; from scipy.spatial import cKDTree
z=np.load('$W/soled.npz'); V=z['v'].astype(float); F=z['f']; p=z['protect'].astype(bool); c=V[F].mean(1)
d,_=cKDTree(c[p]).query(c, distance_upper_bound=1.0); np.save('$W/protect_d.npy', p|np.isfinite(d)); np.save('$W/person_s.npy', z['person'].astype(np.int8))"
  step crease "$PY" scripts/crease_cut.py $W/soled.npz $W/creased.npz --band-mm 0.40 --decided $W/protect_d.npy --person $W/person_s.npy > $K/crease.log
  step weld "$PY" scripts/weld_safe.py $W/creased.npz $W/welded_w.npz > $K/weld.log
  step micro "$PY" $F/s7_microedge.py $W/welded_w.npz $W/welded.npz 3e-4 > /dev/null
  "$PY" $TA/split_pinch.py $W/welded.npz > /dev/null; "$PY" $TA/drop_micro_bodies.py $W/welded.npz > /dev/null
  "$PY" -c "
import numpy as np
z=dict(np.load('$W/welded.npz')); t=float('$TURN'); c,s=np.cos(np.radians(t)),np.sin(np.radians(t))
z['v']=(np.asarray(z['v'],float)@np.array([[c,s,0],[-s,c,0],[0,0,1]])).astype(z['v'].dtype); np.savez('$W/turned.npz', **z)"
fi
if at finish; then  # = color_r1/final_chain.sh + final_export.sh (s9e, s9g; the r1 beard passes s9h-j are replaced by r1b)
  step autofix "$PY" $F/s9_autofix.py $W/turned.npz $TURN $W/fixed_s9.npz $K/s9 > $K/s9.log 2>&1 || true
  step s9c_headrevert "$PY" $F/s9c_headrevert.py $W/turned.npz $W/fixed_s9.npz $W/fixed_s9c.npz $TURN > /dev/null
  step s9b_despeckle "$PY" $F/s9b_despeckle.py $W/turned.npz $W/fixed_s9c.npz $K/s9/protect.npy $W/final.npz $K/s9b.json 0.5 > /dev/null
  "$PY" $TA/split_pinch.py $W/final.npz > /dev/null; "$PY" $TA/drop_micro_bodies.py $W/final.npz > /dev/null
  "$PY" -c "import numpy as np; z=np.load('$W/final.npz'); np.save('$K/person.npy', z['person'].astype(np.int8))"
  step hair_edge1 "$PY" $F/hair_edge_frames.py $W/final.npz $K/person.npy $K/hair_edge.json $K/hair_edge > $K/he1.log 2>&1 || true
  step s9d_spots "$PY" $F/s9d_spots.py $W/final.npz $K/hair_edge.json person2 $W/final_d.npz > /dev/null
  step s9e_islands "$PY" $F/s9e_islands.py $W/final_d.npz $W/final_e.npz $TURN > /dev/null
  step s9g_cuff "$PY" $F/s9g_cuff.py $W/final_e.npz $W/final_g.npz > /dev/null
fi
if at r1b; then   # owner circles of round r1b (clay edits), in the MID3 order
  step b1_beard_clay "$PY" $F/b1_beard_clay.py $W/final_g.npz $W/beard2.npz 400 > $K/b1.log
  step b2_beard_fix "$PY" $F/b2_beard_fix.py $W/beard2.npz $W/final_g.npz $W/beard3.npz > $K/b2.log
  step b5_boy_fix "$PY" $F/b5_boy_fix.py $W/beard3.npz $W/boy6.npz > $K/b5.log
  step b6_brow_sideburn "$PY" $F/b6_brow_sideburn.py $W/boy6.npz $W/hair6.npz > $K/b6.log
  step b7_boy_hairline "$PY" $F/b7_boy_hairline.py $W/hair6.npz $W/hl7.npz > $K/b7.log
  step b8_leakfix "$PY" $F/b8_leakfix.py $W/hl7.npz $F/football_dad_son.npz > $K/b8.log
fi
if at export; then
  rm -f $OUT/*
  step export "$PY" scripts/fig.py export $JOB $OUT $F/football_dad_son.npz --tilt -45 --no-gate --prefix fast > $K/export.log
  grep -E "PAUSE|Hand" $K/export.log
  M=$(ls $OUT/*-U1.3mf)
  step gate "$PY" scripts/fig.py gate $JOB $M --npz $F/football_dad_son.npz --fragile --tilt -45 --report $K/gate.json > $K/gate.log 2>&1 || true
  grep -E "^(PASS|FAIL)" $K/gate.log | grep -v "  [a-z]*-[0-9]" || true
  step verify "$PY" scripts/verify_3mf.py $M > $K/verify.log 2>&1 || true; tail -1 $K/verify.log
fi
if at ready; then
  M=$(ls $OUT/*-U1.3mf)
  step ready "$PY" $TA/tilt_project.py $M projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf $R/_tmp.3mf \
    --tilt-x -45 --turn 0 --pause $PAUSES --layer 0.16 --support-base 2 > $K/ready.log
  "$PY" $J/color_r1/ready_place.py $R/_tmp.3mf $R/FootballDadSon-fast-READY.3mf 35 0 15 140 && rm -f $R/_tmp.3mf
  step check_ready "$PY" scripts/check_ready.py $R/FootballDadSon-fast-READY.3mf --expect $PAUSES > $K/check_ready.log 2>&1 || true
  tail -9 $K/check_ready.log
fi
echo "FAST CHAIN DONE in $(( $(date +%s) - T0 )) s"

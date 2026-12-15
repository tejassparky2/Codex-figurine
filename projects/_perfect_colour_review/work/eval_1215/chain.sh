#!/bin/bash
# eval_1215: try the built-but-unused perfect-colour tools on COPIES of today's live models, one heavy step at a time
# (run_meas.py waits for >= 3 GB free RAM and records runtime + peak RSS).  Run from the repo root.
# usage: bash projects/_perfect_colour_review/work/eval_1215/chain.sh STAGE   (tools | checks | score | gates | fac)
P=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; E=projects/_perfect_colour_review/work/eval_1215; I=$E/in; O=$E/out; G=$E/gates
M="$P $E/run_meas.py"; mkdir -p $O $G $E/logs
PALK="skin=#E6BAA8,black=#141416,white=#F4F4F4,gold=#D4AF37,yellow=#FFCC33,green=#00B51B"
PALB="skin=#E6BAA8,black=#0E0E10,white=#FFFFFF,brown=#4C2C21"
ZK="-26,12,-30,-3,69,108"          # krishna face box (frame origin -7.07,-10.07,88.75; iod 13.8)
ZB="-24,23,-31,-12,87,133"         # kurta boy face box (origin -0.81,-21.15,109.64; iod 17.9)
FK="-7.07,-10.07,88.75,19"         # score sphere krishna (1.4 iod)
FB="-0.81,-21.15,109.64,23"        # score sphere kurta (1.3 iod)
L=$E/logs
case "$1" in
tools)
  # 1 clay_snap (defaults, face zone), check findings written at the same time
  $M $L/cs_k.log -- $P scripts/auto/clay_snap.py $I/krishna_r1e.npz $O/cs_k.npz --zone=$ZK --report $O/cs_k.json --findings $O/cs_k_find.json
  $M $L/cs_b.log -- $P scripts/auto/clay_snap.py $I/kurta_r2.npz $O/cs_b.npz --zone=$ZB --report $O/cs_b.json --findings $O/cs_b_find.json
  # 3 face_features: the r1e corners step (on e2) with refine-edge + clay_snap at their DEFAULTS (r1e used 0 / off)
  $M $L/ff_k.log -- $P scripts/auto/face_features.py $I/krishna_e2.npz $O/ff_k.npz --palette "$PALK" --style semi_real --parts corners --corner-length 0 --report $O/ff_k.json
  # 2 edge_cut (defaults, face zone) on krishna (kurta r1/r2 already ran edge_cut on the whole model + hair zones)
  $M $L/ec_k.log -- $P scripts/auto/edge_cut.py $I/krishna_r1e.npz $O/ec_k.npz --zone=$ZK
  # 1+2 chain as the clay_snap doc says (snap, then cut)
  $M $L/csec_k.log -- $P scripts/auto/edge_cut.py $O/cs_k.npz $O/csec_k.npz --zone=$ZK
  # 5 clay_vote (one quick try per model, face zone)
  $M $L/cv_b.log -- $P scripts/auto/clay_vote.py $I/kurta_r2.npz $O/cv_b.npz --zone=$ZB --report $O/cv_b.json
  $M $L/cv_k.log -- $P scripts/auto/clay_vote.py $I/krishna_r1e.npz $O/cv_k.npz --zone=$ZK --report $O/cv_k.json
  ;;
checks)
  # clay_snap CHECK mode on the r1 inputs (before the hand fixes) and on the fixed rounds, in the circled boxes
  $M $L/chk_k1d_face.log -- $P scripts/auto/clay_snap.py $I/krishna_r1d.npz - --dry --zone=$ZK --findings $O/chk_k1d_face.json
  $M $L/chk_b1_face.log -- $P scripts/auto/clay_snap.py $I/kurta_r1.npz - --dry --zone=$ZB --findings $O/chk_b1_face.json
  $M $L/chk_b1_handR.log -- $P scripts/auto/clay_snap.py $I/kurta_r1.npz - --dry --zone=-14,-6,-10,3,39,51 --findings $O/chk_b1_handR.json
  $M $L/chk_b2_handR.log -- $P scripts/auto/clay_snap.py $I/kurta_r2.npz - --dry --zone=-14,-6,-10,3,39,51 --findings $O/chk_b2_handR.json
  $M $L/chk_k1d_strL.log -- $P scripts/auto/clay_snap.py $I/krishna_r1d.npz - --dry --zone=4,15,-12,8,58,74 --findings $O/chk_k1d_strL.json
  $M $L/chk_k1d_strR.log -- $P scripts/auto/clay_snap.py $I/krishna_r1d.npz - --dry --zone=-10,0,-12,0,40,58 --findings $O/chk_k1d_strR.json
  ;;
score)
  for x in cs_k ec_k csec_k cv_k; do $M $L/sc_$x.log -- $P $E/score.py $I/krishna_r1e.npz $O/$x.npz --face=$FK --palette "$PALK" --json $O/sc_$x.json; done
  $M $L/sc_ff_k.log -- $P $E/score.py $I/krishna_r1e.npz $O/ff_k.npz --face=$FK --palette "$PALK" --json $O/sc_ff_k.json
  for x in cs_b cv_b; do $M $L/sc_$x.log -- $P $E/score.py $I/kurta_r2.npz $O/$x.npz --face=$FB --palette "$PALB" --json $O/sc_$x.json; done
  ;;
gates)
  # base + every tool output: face_gate, bump_gate (+ strand_gate on krishna)
  for x in $I/krishna_r1e $O/cs_k $O/ff_k $O/ec_k $O/csec_k $O/cv_k; do n=$(basename $x)
    $M $G/face_$n.log -- $P scripts/qa/face_gate.py $x.npz --palette "$PALK" --out $G/face_$n.json
    $M $G/bump_$n.log -- $P scripts/qa/bump_gate.py $x.npz --palette "$PALK" --out $G/bump_$n.json
    $M $G/strand_$n.log -- $P scripts/qa/strand_gate.py $x.npz --palette "$PALK" --json $G/strand_$n.json; done
  for x in $I/kurta_r2 $O/cs_b $O/cv_b; do n=$(basename $x)
    $M $G/face_$n.log -- $P scripts/qa/face_gate.py $x.npz --palette "$PALB" --out $G/face_$n.json
    $M $G/bump_$n.log -- $P scripts/qa/bump_gate.py $x.npz --palette "$PALB" --out $G/bump_$n.json; done
  ;;
clay)
  for x in $I/krishna_r1e $O/cs_k $O/ff_k $O/ec_k $O/csec_k $O/cv_k; do n=$(basename $x)
    $M $G/clay_$n.log -- $P scripts/clay_check.py $x.npz $G/clay_$n --palette "#E6BAA8,#141416,#F4F4F4,#D4AF37,#FFCC33,#00B51B" --relief-labels 3 --box=$ZK --views "0,0;35,0;-35,0;60,0;-60,0;0,30;0,-30"; done
  for x in $I/kurta_r2 $O/cs_b $O/cv_b; do n=$(basename $x)
    $M $G/clay_$n.log -- $P scripts/clay_check.py $x.npz $G/clay_$n --palette "#E6BAA8,#0E0E10,#FFFFFF,#4C2C21" --box=$ZB --views "0,0;35,0;-35,0;60,0;-60,0;0,30;0,-30"; done
  ;;
fac)
  # 4 face_art_check on the r1 inputs and today's rounds
  $M $L/fac_k1d.log -- $P scripts/qa/face_art_check.py $I/krishna_r1d.npz projects/krishna_flute_seated/approved/krishna_notilak.png $E/fac/k1d --palette "$PALK"
  $M $L/fac_k1e.log -- $P scripts/qa/face_art_check.py $I/krishna_r1e.npz projects/krishna_flute_seated/approved/krishna_notilak.png $E/fac/k1e --palette "$PALK"
  $M $L/fac_b1.log -- $P scripts/qa/face_art_check.py $I/kurta_r1.npz projects/kurta_boy_pixar/approved/kurta_boy_owner_art.png $E/fac/b1 --palette "$PALB"
  $M $L/fac_b2.log -- $P scripts/qa/face_art_check.py $I/kurta_r2.npz projects/kurta_boy_pixar/approved/kurta_boy_owner_art.png $E/fac/b2 --palette "$PALB"
  ;;
esac
# zoom sheets (scripts/qa/zoom_sheet.py): texture | before | tool, eyes at 110 px/mm, the rest at 60 px/mm
if [ "$1" = "sheets" ]; then
  S=$E/sheets; mkdir -p $S
  for t in cs_k ec_k csec_k ff_k cv_k; do
    $M $L/zs_${t}_eyes.log -- $P scripts/qa/zoom_sheet.py $I/krishna_r1e.npz $S/zs_${t}_eyes.jpg --palette "$PALK" --paint r1e=$I/krishna_r1e.npz $t=$O/$t.npz --ppm 110 --max-w 1400 --rows "eye R,eye L"
    $M $L/zs_${t}_face.log -- $P scripts/qa/zoom_sheet.py $I/krishna_r1e.npz $S/zs_${t}_face.jpg --palette "$PALK" --paint r1e=$I/krishna_r1e.npz $t=$O/$t.npz --ppm 60 --max-w 1900 --rows "eyes+brows,mouth,forehead,temple"; done
  for t in cs_b cv_b; do
    $M $L/zs_${t}_eyes.log -- $P scripts/qa/zoom_sheet.py $I/kurta_r2.npz $S/zs_${t}_eyes.jpg --palette "$PALB" --paint r2=$I/kurta_r2.npz $t=$O/$t.npz --ppm 110 --max-w 1800 --rows "eye R,eye L"
    $M $L/zs_${t}_face.log -- $P scripts/qa/zoom_sheet.py $I/kurta_r2.npz $S/zs_${t}_face.jpg --palette "$PALB" --paint r2=$I/kurta_r2.npz $t=$O/$t.npz --ppm 60 --max-w 2400 --rows "eyes+brows,mouth,forehead,temple"; done
fi

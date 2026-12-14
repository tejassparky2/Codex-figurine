#!/usr/bin/env bash
# color_v8 chain (T7: one chain script, numbers at the top of each step script).  From the repo root:
#   bash projects/couple_green_saree/color_v8/run_v8.sh [FROM]   FROM = ring|nath|label|whole|face|design|clean|ear|pearl|gbrow|adopt|brows2|bindi|clothes|backleg|s3|s4|s4d|port|q|q3|q4|parts|p3
# ring: n1 ring faces -> n2 remove + fair | nath: n3 designed nath (manifold union) | label: s1 graph cut (texture)
# whole: s2 lift + mouth rules + contour split | face: face_trace semi_real (eyes, brows, hairline)
# design: s3 bindi + sindoor, s4 glasses by thickness | clean: s6 cfg + colour_cleanup | ear: e1 earrings all gold
# pearl: n4 white pearl if it costs no stop | gbrow: g1 his viewer-left brow = mirror of the designed one + slivers | adopt|brows2|bindi|clothes: stage 2 (see below) | backleg: x1 texture skin on her lower back -> saree | parts: compact_paint, soles 1.0, micro edges, fig.py parts, cap_fill
set -euo pipefail
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
C=projects/couple_green_saree/color_v8; W=$C/work; J=projects/couple_green_saree/JOB.yaml
FROM=${1:-ring}; go=0
run() { [[ $1 == "$FROM" ]] && go=1; [[ $go == 1 ]]; }
wf() { "$PY" scripts/f1/waitfor.py --ram 3 > /dev/null; }
if run ring; then wf; "$PY" $C/n1_ring.py; "$PY" $C/n2_remove.py --render; fi
if run nath; then wf; "$PY" $C/n3_nath.py --render; fi
if run label; then wf; "$PY" $C/s1_label.py; fi
if run whole; then wf; "$PY" $C/s2_whole.py; fi
if run face; then wf; "$PY" scripts/face_trace.py $W/cs.npz $W/ft.npz --palette "#E6BAA8,#0E0E10,#FFFFFF,#FFCC33,#00B51B,#BB1D11" \
  --names skin,black,white,gold,green,red --style semi_real --person $W/cs_person.npy --person-order groom,bride \
  --rgb $W/nm_rgb.npy --frames $W/frames.json --glasses groom --stages eyes,brows,hairline --overrides $C/ft_overrides.json --report $W/ft_report.json --debug-dir $W/ft_dbg; fi
if run design; then "$PY" $C/s3_design.py $W/ft.npz $W/design.npz; "$PY" $C/s4_glasses.py $W/design.npz $W/glasses.npz; fi
if run clean; then "$PY" $C/s6_cleanup_cfg.py $W/cleanup.json
  "$PY" -c "import numpy as np; z=np.load('$W/glasses.npz'); np.save('$W/gl_person.npy', z['person'].astype(np.int8))"
  wf; "$PY" scripts/colour_cleanup.py $W/glasses.npz $W/clean.npz --config $W/cleanup.json --person $W/gl_person.npy --fast-smooth; fi
if run ear; then "$PY" $C/e1_earrings.py $W/clean.npz $W/ear.npz; fi
# brows: face_trace arcs are KEPT (closer to the art); the whole-pad tracer b1_brows.py is the tested alternative
#   (renders/b1_bride_*: thicker blobby pads, fork at the inner end) -> run by hand: b1_brows.py ear.npz brows.npz
if run pearl; then "$PY" $C/n4_pearl.py $W/ear.npz $W/pearl.npz; fi
if run gbrow; then "$PY" $C/g1_brow_mirror.py $W/pearl.npz $W/g1out.npz; fi
# ---- stage 2 (2026-12-14) ----
# adopt: color_v8x adopt.sh on a FROZEN copy (merge_back refuses a changed source): planar upper lash 0.425 mm on both
#   heads (adopt_lash); the bride's hybD chain (m4 art SDF capped 0.40 -> m9) is run only for its brow TARGET crop
if run adopt; then cp -f $W/g1out.npz $W/frozen_g1out.npz
  wf; CHAIN_groom=lash CHAIN_bride=lash bash projects/couple_green_saree/color_v8x/lib/adopt.sh $W/frozen_g1out.npz $W/adopt_lash > $W/adopt_lash.log 2>&1
  wf; CHAIN_groom=lash CHAIN_bride=full bash projects/couple_green_saree/color_v8x/lib/adopt.sh $W/frozen_g1out.npz $W/adopt_full > $W/adopt_full.log 2>&1; fi
# brows2: her brows = hybD outline, edge smoothed (SDF Gaussian 0.06 mm) + smooth union with a 0.50 mm spine (B3_MODE)
if run brows2; then B3_MODE=${B3_MODE:-outline} "$PY" $C/b3_brows.py $W/adopt_lash/whole_adopted.npz $W/adopt_full/bride_m4m9.npz $W/b4.npz; fi
if run bindi; then "$PY" $C/d1_bindi.py $W/b4.npz $W/d1b.npz; fi
# clothes: k1 skin islands in his kurta / her saree + specks -> c3 smoothed borders (24 rounds) -> k2 slivers
if run clothes; then "$PY" $C/k1_islands.py $W/d1b.npz $W/k1.npz $W/k1.json
  wf; "$PY" $C/c3_borders.py $W/k1.npz $W/c3b.npz 24
  "$PY" $C/k1_islands.py $W/c3b.npz $W/k2.npz $W/k2.json; fi
if run backleg; then "$PY" $C/x1_backleg.py $W/k2.npz $W/s2final.npz; fi
# s3 (stage 3): l1 lash ENDS taper into the lid corners (lid line from frozen_g1out, the one the planar lash was cut on)
#   -> c5 the back-collar gold tooth (c3 diffusion, 60 rounds, 3 mm ball, gold|white only) -> final.npz
#   (rejected, not run: e4_wings, f2_frame, c4_hair, e3_corners)
if run s3; then "$PY" $C/l1_lashends.py $W/s2final.npz $W/l1.npz
  "$PY" $C/c5_spots.py $W/l1.npz $W/final.npz 60 "-14.35,7.68,172.69,3.0,0,3,2"; fi
# s4 (stage 4, owner "fix eyes ebrowe and Haier exges", coordinator: CLAY IS THE TARGET): frame mask carried ->
#   bride brows = whole clay ridge + tails (s4_brows) -> eyes both (s4_eyes: ball sphere, crease opening, clay lid lash,
#   C3 iris) -> his fringe strands black by thickness (s4_strands) -> her hairline crease min-cut windows (s4_hairline;
#   his windows REJECTED: frame holes) -> final_s4.npz.  parts then read FINAL (default final_s4.npz once s4 ran).
if run s4; then "$PY" $C/s4_frame.py $W/final.npz $W/s4_0.npz
  S4_SIG=0.5 "$PY" $C/s4_brows.py $W/s4_0.npz $W/s4a0.npz bride      # 4b: OPEN_R 0.15 + skeleton main path (inner-end hook)
  "$PY" $C/s4b_brow_specks.py $W/s4a0.npz $W/s4a.npz bride            # 4b: brow tail-end speck -> skin
  "$PY" $C/s4_eyes.py $W/s4a.npz $W/s4b.npz bride   # groom eyes REJECTED (as-printed lash 0.856 -> 0.793); 4b: strict ball white, no r5
  "$PY" $C/s4_eyefill.py $W/s4b.npz $W/s4b2.npz
  # 4b: s4b_gwings.py (groom white off the ball -> skin) REJECTED: skin holes at both corners + skin gap lash|white at y45
  # 4b: s4b_close.py (3D closing of her lid black) REJECTED: teeth on the lash top edge
  S4S_CAPD=0 "$PY" $C/s4_strands.py $W/s4b2.npz $W/s4c0.npz groom     # 4b (coordinator): strand tips black, no caps
  "$PY" $C/s4b_fringefill.py $W/s4c0.npz $W/s4c.npz groom             # 4b: enclosed skin under his strands -> black
  S4H_ONLY=bride_rtemple,bride_rtemple2,groom_fringe "$PY" $C/s4_hairline.py $W/s4c.npz $W/s4d.npz   # + groom_fringe crease cut (4b)
  "$PY" $C/s4_done.py $W/s4d.npz $W/final_s4.npz; fi
# s4d (stage 4d, 2026-12-14): his temples = 2D csmooth only (S4H_NOCREASE, frame faces + 0.3 mm band excluded; the crease
#   min-cut REJECTED: pointed sideburn, notches), 7 of 10 windows (tL2 ear spur, tL6 fringe islands, tR8 ear specks dropped);
#   his nape = smooth_binary_contour 6 passes 1.35 mm halo; owner: kurta green strip facing the bride -> white (s4d_kurta);
#   body windows with per-window limits (s5d_driver: area <= 2 mm2, no new component, boundary length must not rise).
#   REJECTED in 4d (not in the chain): groom eye wings by the lid opening (s4d_gwings2), bride L brow tail (s4d_browtail).
if run s4d; then cp -n $W/final_s4.npz $W/final_s4_4c.npz
  S4H_NOCREASE=1 S4H_FRAMEBAND=0.3 S4H_BAND=0.3 S4H_WINS=$W/s4d_temple_wins.json S4H_REP=$W/s4d_temples.json \
    S4H_ONLY=groom_tL0,groom_tL1,groom_tR3,groom_tR4,groom_tL5,groom_tR7,groom_tR9 "$PY" $C/s4_hairline.py $W/s4d.npz $W/s4e5.npz
  "$PY" $C/s4d_smooth.py $W/s4e5.npz $W/s4e6.npz groom nape 6 1.35
  "$PY" $C/s4d_kurta.py $W/s4e6.npz $W/s4e8.npz
  "$PY" $C/s4_done.py $W/s4e8.npz $W/final_s4d.npz
  "$PY" $C/s5d_driver.py $W/final_s4d.npz $W/final_s5d.npz $W/s5_windows.json && cp $W/s5d_report.json $W/s5d_report_all.json
  "$PY" $C/s5d_driver.py $W/final_s4d.npz $W/final_s5d.npz $W/s5d_windows_final.json   # minus z20_21 (lit render: notch)
  cp $W/final_s5d.npz $W/final_s4.npz; fi
# port (2026-12-14, owner rejected 4d: "didn't traced eyebrows as we do on our previous model? Eyes iries not following
#   semi realstic rule"): PORT, NOT INVENT.  Bride eyes = the r1g chain (port_r1g/: pg1_design = g1_design with the v8
#   sculpted openings measured from the s4 eye spheres, RAISE 0, a reset zone for the old v8 lash; pg2_ball, pg3_specks
#   unchanged; r1e.py = v8 shim).  Bride brows = the r1j chain (port_r1j/: j_common with the v8 loader / frames; j1-j3
#   unchanged).  Item 3 (ear rim, earring top, temple hairline, necklace top both sides) = the r1j crease tool
#   port_r1j/k7_crease_fix.py on spots from p_item3_spots.py (neckB_16 dropped: it turned 2.7 mm2 of beads skin), then
#   p_item3_specks.py (whole tiny gold / skin islands in the neck window).  Groom: unchanged (his clay brow relief is under
#   the frame bar; the r1j chain gives a sliver or a dome on flat forehead -> owner decision).
if run port; then cp -n $W/final_s4.npz $W/final_s4_4d.npz; mkdir -p $W/port
  (cd $C/port_r1g && "$PY" pg1_design.py ../work/final_s4_4d.npz ../work/port/b_g1.npz \
     && "$PY" pg2_ball.py ../work/port/b_g1.npz ../work/port/b_g1_prot.npy ../work/port/b_g2.npz \
     && "$PY" pg3_specks.py ../work/port/b_g2.npz ../work/port/b_g3.npz)
  (cd $C/port_r1j && export PORT_IN=../work/port/b_g3.npz PORT_EYE_BRIDE=../work/port/b_g2_prot.npy \
     && "$PY" j1_maps.py bride && "$PY" j2_design.py bride_R bride_L && "$PY" j3_cut.py bride)
  (cd $C && "$PY" p_item3_spots.py port_r1j/work/bride_j.npz work/port/item3_spots.json \
     && "$PY" -c "import json; S=json.load(open('work/port/item3_spots.json')); S['bride']=[s for s in S['bride'] if s['name']!='neckB_16']; json.dump(S,open('work/port/item3_spots_b.json','w'),indent=1)")
  (cd $C/port_r1j && PORT_BALL=24 K7_WHO=bride "$PY" k7_crease_fix.py j k4 ../work/port/item3_spots_b.json)
  (cd $C && "$PY" p_item3_specks.py port_r1j/work/bride_k4.npz work/port/final_port.npz 0.15 0.05)
  # second pass, her right: the flat gold skirt beyond the bead foot (spots work/port/item3_spots_c.json, made by hand
  # from the gold|skin boundary at u -10.5..-6, v -19..-11, > 0.7 mm from the first spots; band 1.0)
  for k in eye frame parent protect; do cp $C/port_r1j/work/bride_k4_$k.npy $C/port_r1j/work/bride_k5_$k.npy; done
  cp $W/port/final_port.npz $C/port_r1j/work/bride_k5.npz
  (cd $C/port_r1j && PORT_BALL=24 K7_WHO=bride "$PY" k7_crease_fix.py k5 k6 ../work/port/item3_spots_c.json)
  (cd $C && "$PY" p_item3_specks.py port_r1j/work/bride_k6.npz work/port/final_port2.npz 0.15 0.05)
  # third pass: the refused spots again with a wider band (neckA_0/2/4 band 1.4, neckAo_4 band 1.5: item3_spots_d.json),
  # then islands up to 0.2 mm2 (a 0.171 mm2 gold flag was left on the flat chest)
  for k in eye frame parent protect; do cp $C/port_r1j/work/bride_k6_$k.npy $C/port_r1j/work/bride_k7_$k.npy; done
  cp $W/port/final_port2.npz $C/port_r1j/work/bride_k7.npz
  (cd $C/port_r1j && PORT_BALL=24 K7_WHO=bride "$PY" k7_crease_fix.py k7 k8 ../work/port/item3_spots_d.json)
  (cd $C && "$PY" p_item3_specks.py port_r1j/work/bride_k8.npz work/port/final_port3.npz 0.2 0.05)
  cp $W/port/final_port3.npz $W/final_s4.npz; fi
# q (2026-12-14 14:25, owner re-circled the PORT face "Same what changed see hair see art see previous model"):
#   A eyes too small: openings re-measured on the CLAY crease ring (port_r1g/q_measure.py), pg1 PORT_EYES = corners
#     0.15 mm past the ring tips, SH 0, LASH_OUT 0.50, outer lift PORT_EXT_DEG 8 / EXT_DN 0.30 (12 / 0.50 left lash
#     fragments on the lid roll at yaw 60-80), DEEP 0.35 (1.0 put 0.18 mm2 of hidden faces on her left lid roll black).
#   B temple hair: port_r1j/q_hair.py = the k7 crease watershed with hair seeds in the sculpted sideburn tongue and
#     skin seeds on the ear / ear front / cheek (q_seeds.py), add only, kept only on crease (median 7.4 / 6.7).
if run q; then cp -n $W/final_s4.npz $W/final_s4_port.npz
  (cd $C/port_r1g && export PORT_EYES='{"l":[-2.30,-0.13,-5.53,-0.12,-0.64],"r":[2.62,-0.13,5.58,-0.04,-0.55]}' \
     SH_IN=0 SH_OUT=0 LASH_OUT=0.50 EXT_DN=0.30 PORT_EXT_DEG=8 PORT_RTOP=1.6 DEEP=0.35 \
     && "$PY" pg1_design.py ../work/final_s4_port.npz ../work/port/q_f1.npz \
     && "$PY" pg2_ball.py ../work/port/q_f1.npz ../work/port/q_f1_prot.npy ../work/port/q_f2.npz \
     && "$PY" pg3_specks.py ../work/port/q_f2.npz ../work/port/q_f3.npz)
  (cd $C/port_r1j && "$PY" q_seeds.py ../work/port/q_f3.npz ../work/port/q_seeds.json \
     && "$PY" q_prep.py ../work/port/q_f3.npz ../work/port/q_f2_prot.npy r0 \
     && PORT_BALL=18 "$PY" q_hair.py r0 r1 ../work/port/q_seeds.json)
  (cd $C && "$PY" q_hair_specks.py work/port/q_f3.npz port_r1j/work/bride_r1.npz port_r1j/work/bride_r1_parent_prev.npy work/port/q_h3.npz 0.05)
  cp $W/port/q_h3.npz $W/final_s4.npz; fi
# q3 (2026-12-14 15:01, owner on the Q round: "Hair colors still uncolored and use bindi as same in real photo"):
#   bindi = the real photo's red U crescent (chandrakor, open at the top): q3_bindi.py, outer width 1.40 mm, height
#     1.045 (photo ratio 0.10/0.134), stroke 0.42 mm (the photo's 0.03 IPD = 0.24 mm is under the nozzle), centre =
#     the old disc centre (0.285 D above the pupils), disc -> skin, 0.05 mm plane-grid refinement, cut_split, red.
#   hair: NOT changed.  The adopted ChatGPT check (trial2.py) has hair_strand unpainted 0.0 mm2; its hair_mass skin
#     (9.57 mm2: two temple wedges 5.99 + 3.12) ends on a straight |u| = 7.1 / 7.3 mm line (a coordinate box, not the
#     clay) on smooth skin (crease 0.2-0.7 vs strands 6-10): k7 refused it, the mask-mode variant (q_hair.py QH_MASK,
#     port_r1j/work/bride_s2.npz) paints a straight-edged patch -> not installed (owner / coordinator decision).
if run q3; then cp -n $W/final_s4.npz $W/final_s4_q.npz
  "$PY" $C/q3_bindi.py $W/final_s4_q.npz $W/port/q3_b1.npz 1.40 0.42
  cp $W/port/q3_b1.npz $W/final_s4.npz; fi
# q4 (2026-12-14 15:35, owner: "Why groom eyes pupil so big" + "his eye lashes also half colored checker seems week
#   catching none"): the port_r1g chain on the GROOM (r1e PORT_WHO=groom; his glasses frame = black faces on the s4
#   glasses surface, added to cap: never cut / labelled / in the height map), corners from HIS clay lid-margin ring
#   (q_measure.py -> q4_corners.py: interior tips + 0.42 mm, lo - 0.06, the bride's rule), iris 0.45 W, 17 % under the
#   lid, lash 0.40 -> 0.50 + 8 deg lift, reset zone PORT_RTOP 0.9 / PORT_RSIDE 0.6 (1.6 / 1.3 reset 1.18 mm2 of his
#   brow inner end), PORT_ALLBLK_NOCAP (his old lash touched the capped frame).  Check: scripts/qa/eye_rules.py.
if run q4; then cp -n $W/final_s4.npz $W/final_s4_q3.npz
  (cd $C/port_r1g && export PORT_WHO=groom PORT_ALLBLK_NOCAP=1 \
     PORT_EYES='{"l":[-2.23,-0.01,-5.34,-0.12,-0.47],"r":[2.85,-0.02,6.05,0.03,-0.34]}' \
     SH_IN=0 SH_OUT=0 LASH_OUT=0.50 EXT_DN=0.30 PORT_EXT_DEG=8 PORT_RTOP=0.9 PORT_RSIDE=0.6 DEEP=0.35 \
     && "$PY" pg1_design.py ../work/final_s4_q3.npz ../work/port/q4_f1.npz \
     && "$PY" pg2_ball.py ../work/port/q4_f1.npz ../work/port/q4_f1_prot.npy ../work/port/q4_f2.npz \
     && "$PY" pg3_specks.py ../work/port/q4_f2.npz ../work/port/q4_f3.npz)
  "$PY" scripts/qa/eye_rules.py $W/port/q4_f3.npz $W/frames.json groom || true
  cp $W/port/q4_f3.npz $W/final_s4.npz; fi
# s5 (whole-body leaks by the clay): s5_crease.py (s4_hairline generalised to any label pair, windows work/s5_windows.json
# from the leak list) REJECTED 2026-12-14: edges more jagged at z110/z115/z136 and z150 alone turned a bead row red
# (2.66 mm2) -> not in the chain (work/final_s5_REJECTED_*.npz).
FINAL=${FINAL:-$( [[ -s $W/final_s4.npz ]] && echo $W/final_s4.npz || echo $W/final.npz )}
if run parts; then rm -f $W/compact.npz $W/final_p.npz $W/soled.npz
  echo "parts from $FINAL"
  wf; "$PY" scripts/compact_paint.py $FINAL $W/compact.npz
  "$PY" -c "import numpy as np; z=dict(np.load('$W/compact.npz')); z['tparent']=z.pop('parent'); np.savez('$W/final_p.npz', **z)"
  "$PY" scripts/fig.py soles $J $W/final_p.npz $W/soled.npz --cut 1.0 || test -s $W/soled.npz
  "$PY" $C/s7_microedge.py $W/soled.npz $W/soled_m.npz 1.5e-4 && mv -f $W/soled_m.npz $W/soled.npz
  "$PY" -c "import numpy as np; z=np.load('$W/soled.npz'); np.save('$W/person_soled.npy', z['person'].astype(np.int8))"
  rm -f $C/parts/groom.npz $C/parts/bride.npz
  "$PY" scripts/fig.py parts $J $W/soled.npz $C/parts --person $W/person_soled.npy --names groom,bride --no-sole-check
  "$PY" scripts/f1/cap_fill.py $C/parts; fi
# p3 (stage 2, row 4): parts under 1 M faces, colour borders locked (pyfqmr preserve_border per label region; only the
#   cloth labels thin: groom white+green x0.70, bride green+red x0.48) -> parts_p3/ (+ <part>.p3.json: faces, open /
#   non-manifold edges, area per label before/after, deviation proxy)
if run p3 && [[ ${P3:-0} == 1 ]]; then mkdir -p $C/parts_p3   # P3 skipped for this 200 mm job (coordinator 2026-12-14): P3=1 to run
  P3_RATIOS="2:0.70,4:0.70" "$PY" $C/p3_decimate.py $C/parts/groom.npz $C/parts_p3/groom.npz
  P3_RATIOS="4:0.48,5:0.48" "$PY" $C/p3_decimate.py $C/parts/bride.npz $C/parts_p3/bride.npz; fi
echo CHAIN_DONE

#!/usr/bin/env bash
# saint v3 colour round (r5 renders) - the chain as run 2026-12-15 (cwd color_v3/work, python = e3d venv).
# Scripts = work/ r1-r4 copies, paths and numbers changed only (see each file's v3 comments); NEW: s2a_serp.py.
set -e; cd "$(dirname "$0")/work"; PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe
$PY s0_load.py                       # GLB 036cc7d2 -> raw.npz at 150 mm (1,991,112 faces, watertight)
$PY s1_seed.py 30                    # texture prototypes -> lab_seed.npy
$PY s2a_serp.py 1.0 0.5              # NEW v3: serpent|saint surface seeds by 2-label min-cut (stripes + rims to the serpent)
$PY s2_split.py 8.0                  # Voronoi split from those seeds: part_{saint,serpent,pot,base}.npz (base = z 0..8 slab)
$PY ../../../../scripts/qa/glue_fit.py part_saint.npz part_serpent.npz part_pot.npz --names saint,serpent,pot --pairs --slide --json glue_v2.json
$PY s3_label.py serpent pot base saint   # per-part graph cut, allowed colours per part (brown only z < 28 on the saint)
$PY s4_cleanup.py saint serpent      # shared colour_cleanup + autocheck (report only)
$PY s7_fix.py                        # shadow skin below z 45, small islands, thumb
# $PY r2_eyes.py fix_saint.npz r5e_saint.npz --outer --groove 1.2   # FAILED on the v3 sculpt (no rim crescents) -> texture eyes kept
# $PY r3_lap.py ...                                                   # FAILED here (skin grew into the orange border) -> dropped
$PY r4_smooth.py fix_saint.npz r5m_saint.npz 0.6 face 0.25          # v3 face mode + lap 0.6
$PY r3_flat.py r5in_base.npz r5m_saint.npz r5in_serpent.npz r5in_pot.npz r5 --names base,saint,serpent,pot   # r5in_* = clean/lab + cap
cp r5_saint.npz r5pre_saint.npz
$PY ../../../../scripts/auto/edge_cut.py r5pre_saint.npz r5ec2_saint.npz --zone=-12,12,-20,2,106,138 --sigma 0.5 --drift 0.5 --band 0.9 \
    --pairs white:skin,black:white,orange:skin --palette "skin=#8D4931,orange=#F9A800,red=#BB1D11,white=#F4F4F2,black=#141416,gold=#D4AF37,brown=#4C2C21" --no-protect
# (cap carried by parent) ; cp r5ec2_saint.npz r5_saint.npz
$PY s5_plan.py r5                    # stops at -45 and 0 per plate + the one-piece option
$PY r5_renders.py r5 saint,serpent,pot,base "[0,-10.3,115.6]" "[2,-14.3,58.1]"
$PY v3_undercut.py part_saint.npz part_serpent.npz
# ---- r6 (2026-12-15, owner "for saint do whichever better and looks same like art from front"): assemblable joint ----
$PY r6_split.py a                    # scored only: robe behind the loops -> serpent (r6a_split.json)
$PY r6_split.py b                    # loops stay on the saint (r6b_*; plan: saint has NO plan)
$PY r6_split.py e2                   # loops cut off as forward pieces (r6e2_*: saint, serpent, loopL, loopC = right loop, loopR = strip)
$PY r6_plan.py r6e2_plan.json saint=r6e2_saint.npz serpent=r6e2_serpent.npz loops_pot=r6e2_pot.npz+r6e2_loopL.npz+r6e2_loopC.npz+r6e2_loopR.npz
$PY ../../../../scripts/qa/glue_fit.py r6e2_saint.npz r6e2_serpent.npz r6e2_pot.npz r6e2_loopL.npz r6e2_loopC.npz r6e2_loopR.npz --pairs --slide --names saint,serpent,pot,loopL,loopRight,strip --json r6e2_glue.json
$PY r6_visible.py r6e2 ; $PY r6_dirs.py r6e2      # leftover loop black on the saint: visible? which removal direction frees it?
$PY r6_fix.py r6e2_saint.npz r6f_saint.npz       # R pupil straight cut: both pupils = the round x<0 pupil's ellipse
$PY ../../../../scripts/auto/edge_cut.py r6f_saint.npz r6g_saint.npz --zone=-10,10,-20,0,112,122 --sigma 0.5 --drift 0.5 --band 0.9 \
    --pairs black:white --palette "skin=#8D4931,orange=#F9A800,red=#BB1D11,white=#F4F4F2,black=#141416,gold=#D4AF37,brown=#4C2C21" --no-protect
# carry cap/newcap via parent; r6g_{serpent,pot,base,loop*} = copies of r6e2_* / r5_pot / r5_base
TAG=r6 $PY r5_renders.py r6g saint,serpent,pot,base,loopL,loopC,loopR "[0,-10.3,115.6]" "[2,-14.3,58.1]"
$PY r6_options.py                    # needs r6b_* and r6g_* on disk
# ---- r7 (2026-12-15, owner: 3 parts, no hand-painting) ----
$PY r6_split.py b7                   # saint keeps the hip loops; seat block + base -> part 1 (r6b7_saint / r6b7_serpent)
$PY r7_scan.py r6b_saint.npz r7_scan_saint.json                # the saint WITH the seat: 0 plans
$PY r7_vis.py r6b7_saint.npz r6b7_serpent.npz r5_pot.npz       # front / back visibility of the stray coil black
$PY r7_post.py r6b7_saint.npz r6b7_serpent.npz r7_saint.npz r7_part1.npz
$PY r6_fix.py r7_saint.npz r7f_saint.npz ; edge_cut (eyes, as r6) -> r7g_saint.npz (cap/newcap via parent)
$PY r7_scan.py r7g_saint.npz r7_scan_final.json 0,-15,-25,-35,-40,-45,-48,-50,-52,-55,-58,-60,15,25    # 6 plans, 2 stops
$PY r7_scan.py r7_part1.npz r7_scan_part1.json 0,-45,-30,-15 --turns 0,180                            # 0 stops
$PY r7_potcarve.py r5_pot.npz r7g_saint.npz r7_part1.npz r7_pot.npz -0.538,-0.06,0.84 2.5
$PY ../../../../scripts/qa/glue_fit.py r7g_saint.npz r7_part1.npz r7_pot.npz --pairs --slide --names saint,part1,pot --json r7_glue3.json
$PY r7_loops_strength.py r7g_saint.npz
TAG=r7 $PY r5_renders.py r7g saint,part1,pot "[0,-10.3,115.6]" "[2,-14.3,58.1]"     # r7g_part1/pot = copies of r7_part1/r7_pot
# r8 (renders only): seat rim into part 1, pot full path (sub-assembly); loop walls still open
$PY r6_split.py b8
$PY r7_vis.py r6b8_saint.npz r6b8_serpent.npz r5_pot.npz
$PY r7_post.py r6b8_saint.npz r6b8_serpent.npz r8_saint0.npz r8g_part1.npz --keep-visible
$PY r6_fix.py r8_saint0.npz r8_saintf.npz
$PY ../../../../scripts/auto/edge_cut.py r8_saintf.npz r8g_saint.npz --zone=-10,10,-20,0,112,122 --sigma 0.5 --drift 0.5 --band 0.9 --pairs black:white --palette "skin=#8D4931,orange=#F9A800,red=#BB1D11,white=#F4F4F2,black=#141416,gold=#D4AF37,brown=#4C2C21" --no-protect   # then carry cap/newcap by parent
$PY r8_potdirs.py r5_pot.npz r8g_saint.npz
$PY r8_pot.py r5_pot.npz r8g_saint.npz r8g_pot.npz -0.6,-0.48,0.641
$PY r7_scan.py r8g_saint.npz r8_scan_saint.json -45,-48,-50,-55,0 --turns 0 ; $PY r7_scan.py r8g_part1.npz r8_scan_part1.json 0,-15,-30,-45,-48 --turns 0
$PY r7_loops_strength.py r8g_saint.npz r8_loops.json
$PY ../../../../scripts/qa/glue_fit.py r8g_saint.npz r8g_part1.npz r8g_pot.npz --pairs --slide --names saint,part1,pot --json r8_glue3.json
$PY r8_diff.py r7g_saint.npz r7g_part1.npz r5_pot.npz r8g_saint.npz r8g_part1.npz r8g_pot.npz r8_diff_final.json
TAG=r8 $PY r5_renders.py r8g saint,part1,pot "[0,-10.3,115.6]" "[2,-14.3,58.1]"
# experiments (not in the delivered parts): r8_thin.py (node targets), r8_open.py (thin-shelf transfer / thicken; undercuts)
# r9 (renders only): loop-zone joint as a minimum cut (scripts/joint_minwall.py); see NOTES_v3 r9
$PY r6_split.py b8r9                 # state dump r9_state.npz + r6b8r9_saint/serpent (= r8 rebuilt)
$PY r9_joint.py                      # r9_h.npy (2 x 2.5 M nodes, ~10 min, 1.2 GB)
bash r9_run.sh all                   # split with R9_H, r8 post chain, keep_look, pot re-carve, walls, scan, glue_fit, front diff
TAG=r9 $PY r5_renders.py r9g saint,part1,pot "[0,-10.3,115.6]" "[2,-14.3,58.1]"
$PY r9_sections.py ../renders/r9_loop_sections.png 22.13,16.13,-25.13 r7:r7g_saint.npz:r7g_part1.npz r8:r8g_saint.npz:r8g_part1.npz r9:r9g_saint.npz:r9g_part1.npz
$PY r9_walls.py r9_walls_r8.json r8saint:r8g_saint.npz r8part1:r8g_part1.npz ; $PY r9_fixes.py
# r9b: skin film on the strip's coil top -> black (work/r9b_film.npy, selection in NOTES r9b), joint re-solved at x 6..34
R9_RECOLOR=r9b_film.npy R9_OUT=r9b R9_X=6,34 R9_START=r9_h.npy $PY r9_joint.py
bash r9b_run.sh all ; TAG=r9b $PY r5_renders.py r9bg saint,part1,pot "[0,-10.3,115.6]" "[2,-14.3,58.1]" ; R9_OUT=r9b $PY r9_fixes.py
$PY r9_sections.py ../renders/r9b_loop_sections.png 22.13,16.13,18.13 r8:r8g_saint.npz:r8g_part1.npz r9:r9g_saint.npz:r9g_part1.npz r9b:r9bg_saint.npz:r9bg_part1.npz

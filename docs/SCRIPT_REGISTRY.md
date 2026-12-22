# Script registry: which script to run for each step (reuse first, write new code only for a GAP)

Owner 2026-12-09: "use script which passed atlest 3 models so it reusable ... only make new script which didn't got
fixed from those". Built from a scan of every job under `projects/` (which scripts each job calls) plus the job
outcomes (printed / sent / approved). Pairs with `docs/PROVEN_METHODS.md` (the WHAT); this file is the WHICH FILE.

## Rules for every worker
1. For each step, run the script in this table. Change only the numbers for the new mesh (centres, sizes, palette,
   frame). Do not rewrite it, do not "improve" it inside a round.
2. A new script is allowed only for a row marked **GAP**, or after the listed script was run and failed on this model
   (say how, with numbers, in the report). Keep it under the job folder and add a row here when it works.
3. Copy job-local tools from the path given here (the newest copy that passed), not from a random older job.
4. Report: list every step with the script used. A step with a new script needs its GAP / failure reason.
5. Time box: ~45 min per round, checkpoint render at ~20 min (memory time-box-workers).

Status: **A** = passed on >= 3 models, reuse as-is. **B** = passed on 2 models, reuse, it becomes A on the 3rd.
**C** = proven on 1 model, reuse when the case matches. **GAP** = no proven tool yet.
Models: tb = teal_shirt_bust (printed), wtj = white_tee_jeans (sent, approved), f70 = family_70th (printed),
cgs = couple_gown_sherwani (r5u-r8 sent), fds = football_dad_son (READY), cgr = couple_green_saree (rounds),
ssm = seated_sweatshirt_mala (r1 renders), + older P1/P2 jobs (barista, krishna, greenshirt, ...).

## Shared scripts (`scripts/`, `pipeline/`): already one source
| Step | Script | Status | Passed on |
|---|---|---|---|
| Job file, measure, plan, parts, export, gate, base | `scripts/fig.py` (init/validate/measure/plan/parts/export/gate/base) | A | cgs cgr f70 fds ssm tb wtj |
| Intake (GLB measure, frames, eye/brow uv) | `scripts/intake.py` / `pipeline/intake.py` | A | cgs cgr ssm tb wtj |
| Storage after each round (lossless dedup of npz/npy) | `scripts/npz_store.py pack projects/<job>` (+ `unpack`, `stats`, `gc`) | A (new 2026-12-15, selftest 10/10) | all jobs |
| Pause plan + stop count | `scripts/pause_plan.py` (`assign_heads_min_pauses`, `count_stops`) | A | cgs cgr f70 fds ssm |
| Turn x tilt scan | `projects/couple_gown_sherwani/tools/orient_scan.py` | B | cgs cgr |
| Mesh decimate to the P3 edge | `scripts/f1/bambu_simplify.py` (Bambu QEC) | C | ssm (Hausdorff p99 0.005 mm) |
| Conforming cut (watertight contour split) | `pipeline/conforming_cut.py` (`split`); weld check `scripts/weld_safe.py` | A | f70 r14, cgs r6-r8, cgr, fds |
| Raised parts by shape (buttons, bangles, chains) | `scripts/f1/relief_lock.py` (Gemini locks) | B | cgs fds |
| Small fine designs (irises, teeth) at sub-triangle size | `scripts/decal_refine.py` | A | tb wtj f70 cgs cgr ssm + 4 older |
| Edge polish on hair/brow/beard | `scripts/face_trace.py --polish-only` | A | cgs cgr fds ssm |
| Speck cleanup with protect masks | `scripts/colour_cleanup.py` | A | cgs cgr fds ssm |
| Multi-label exact cut (3+ colours meeting in one triangle: eye corners, lash ends, hair/frame junctions) | `scripts/multicut.py` `cut_robust(V,F,S,...)` (Python port of ChatGPT round-2 cut.cpp; selftest_multicut 32/32) | C (new 2026-12-14) | library only: use for DESIGNED signed-distance fields; re-cutting finished labels with smoothed scores softened corners on cgr bride eyes (trial scripts/multicut_trial) |
| Eye OPENING on the clay (the sculpted almond, corner to corner; eye step AND checkers use this one trace) | `scripts/eye_opening.py IN.npz FRAMES.json WHO [--exclude glasses.npy] --check --out DIR` (FRAMES `auto` = MediaPipe, WHO `all`); python `EO.trace_eye(V, F, eye, right, up, normal, interocular, keep=)` -> mask, outline polygon (mm + 3-D), corners, W, H, face ids; `EO.check_paint` = skin inside the almond (FAIL > 0.15 mm2) + white on the lids (WARN). `selftest_eye_opening.py` 20/20 (+ `--jobs` real fixtures) | C (new 2026-12-15) | couple bust groom r3e (the trace that fixed it, e1_eyes.py OPEN=sphere); FAILS groom r3c / r3d + bride r3c; saree couple v8 PASS; Pixar sculpted irises: report only; never the cornea / crease interior |
| Eye design rules (iris/W, lid clip, lash cover) | `scripts/qa/eye_rules.py IN.npz frames.json WHO --style semi_real` (FAILED the old groom eyes, PASSES fixed ones). Since 2026-12-15 it measures on the almond from `eye_opening.py` (`--opening crease` = the old cornea-sized interior) and has the rows "skin inside sculpted eye" (FAIL) and "white on the lids" (WARN); `qa/face_gate.py` has the same check as finding `eye_skin_inside` | A | couple green saree 2026-12-14 |
| Glue fit before READY (split models, 2 or more parts) | `scripts/qa/glue_fit.py` (pairwise mode for 3+ parts; `--slide` assembly test: the parts must slide apart along one direction, overlap alone is NOT enough, saint r2 2026-12-14; `--clearance 0.15` = a designed glue gap, saint tseg2 2026-12-16); fix `color_v8/ready/push_out.py` alternated | A | couple green saree, saint 2026-12-14 |
| Glue joint with a minimum wall on both parts (split along a heightfield y = h(x,z); no 0.3-1 mm shelves, slide kept) | `scripts/joint_minwall.py` `optimise(V,F,xs,zs,h0,lo,hi,free,soft=,soft_far=)` (whole joint as ONE minimum cut: joint area x25 inside the solid nearer than `wall` to the surface, ~0 in air; hard bounds per node, soft faces per mm2; `shallow_joint_area` = the measure; `--selftest` 8/8; needs PyMaxflow; ~2.5 M nodes = 2-4 min, 1.2 GB). Job driver to copy: `projects/saint_serpent_throne/color_v3/work/r9_joint.py` (bounds on all 4 nodes round a face, seen skin hard, seen black/orange soft) | C (new 2026-12-15) | saint r9: loop shelves 50.6 -> 0.8 mm2, slide 0.0, plans kept, 4 px front (NOTES_v3 r9); local repairs (column push, node targets, voxel opening) failed 5 times in r8 |
| Glue faces that cannot fold (people hugging: the membrane of `fig.py parts` crosses itself in an armpit; `glue_fit.py` shows overlap at rest) | `scripts/joint_smooth.py WHOLE.npz A.npz B.npz OUT_A OUT_B` (0.5 level of a harmonic field between the two outer skins, 0.25 mm voxels, ~1 min, seam unchanged) | C (new 2026-12-17) | family of 4, mom + girl: 5.7 -> 0.13 mm3, slides free |
| Pin connectors (1.75 mm filament pins, coaxial holes on glue faces) | `scripts/f1/pin_holes.py` (2.0 mm hole, 5 mm per part, 0.3 mm chamfer, wall >= 1.2 mm, axis = slide direction; also builds the 1.9/2.0/2.1 fit-test coupon) | C (new 2026-12-14) | saint pot pin: axis offset 0.0001 mm, min wall 1.29 mm |
| Clay lines (valleys / ridges of the sculpt at eye scale) | `scripts/qa/clay_lines.py` (curvature of heat-smoothed normals, sigma 0.12 mm) | C (new 2026-12-15) | seen on 10 accepted figurines, not owner-reviewed |
| Colour edges onto the clay valley (hairline rim, brow pad, lid) + check mode | `scripts/auto/clay_snap.py IN OUT --zone=..` ; check: `IN - --dry --findings F.json` | C | saree bride skin/hair edge on a valley 16 -> 76-90 %; circles hit 105/144, NOT a pass/fail gate yet |
| Smooth colour edges by cutting triangles (watertight) | `scripts/auto/edge_cut.py` (valley-pinned) | C | selftest_spec 32/32; bride 0 open edges |
| Jagged colour edges beside the sculpted line | `clay_snap.py --reach 0.9 --skeleton 0.7`, then `edge_cut.cut_region(crease_deg=181, valley_k0=0)` (pins OFF, else grooves keep the saw-tooth) | C | saint + serpent seat + Krishna 2026-12-16: about 0.05 mm left |
| Repaint / re-cut colour edges inside a finished READY file | `scripts/patch3mf.py READY OLD.npz NEW.npz OUT` (NEW has `parent`) | C | saint, seat, Krishna: check_ready PASS x3, supports and settings kept |
| Grams per SPOOL (a head that changes colour counts for both) | `scripts/grams_by_spool.py plate_1.gcode "T1,T2,T3,T4" --swap HEAD:spool ...` on the check_ready slice | C | 10 pieces 2026-12-17, head totals = the slicer's; for the filament stock on the website |
| Whole face step: landmarks, eyes, texture brows/lashes, hairline, teeth, refine + snap + cut | `scripts/auto/face_features.py IN OUT --palette .. --style semi_real/pixar` | C | runs on 11 accepted figurines; no owner round yet |
| Zoom sheet per face part: texture / clay / clay lines / paints | `scripts/qa/zoom_sheet.py` (eyes at >= 110 px/mm) | C | used for every claim of 2026-12-15 |
| Pale hairline rim = sculpted hair wall painted skin -> hair | `face_features.py IN OUT --palette .. --parts wall --refine-edge 0 --no-clay-snap` (port of face3/hair_wall.py; OFF by default) | C (2026-12-15) | reproduces face3 on the saree bride (17.3-18.2 vs 17.9 mm2); FAILS on mala (97 mm2, furry hairline at strand ends) and saree groom (44 mm2, forehead creases): opt-in per job, look at the temples |
| Eye corners closed by a designed rule (skin wedge between lash end and lower lid) | `face_features.py IN OUT --palette .. --parts corners --corner-length 0/0.6/1.0 --corner-width 0.42 --refine-edge 0 --no-clay-snap` | C (2026-12-15) | selftest 35/35; saree bride inner wedges 0.30/0.48 -> 0.11-0.18/0.29-0.38 mm2; owner to pick variant A/B/C |
| Face GATE: hair-wall rim, eye-corner wedge, ragged brow tail | `scripts/qa/face_gate.py MESH.npz --palette ..` (exit 1 = FAIL); recall on owner circles `scripts/qa/circle_recall/run_face_gate.py run/score` | C (2026-12-15) | REPORT ONLY: circles 24/47 alone, union 44 -> 45/47; fails every face mesh (no specificity yet); separates saree bride face2 / face3 / corner A-B-C |
| Bump = one colour (beads, studs, rings) + edge sawtooth (tortuosity per label pair, hairline row) + bump fix | `scripts/qa/bump_gate.py MESH.npz --palette .. [--parts P.npz] [--fix OUT.npz --fix-majority gold --fix-from skin]` | C (2026-12-15) | saree bride face3e FAILS classes 1, 2, 3, 5; nails only as two-colour finger parts; fix cleans the stud + ring, most beads |
| Strand = one colour along each bead strand (owner circle krishna r1d 2026-12-15: gold beads in the green strand, strand switching colour at a junction) | `scripts/qa/strand_gate.py MESH.npz --palette .. [--parts P.npz] [--fix OUT.npz --box x0,y0,z0,x1,y1,z1 --only-labels green] [--set X,Y,Z=COLOUR:chain|part]` | C (2026-12-15) | krishna r1e: chains the bump_gate beads (2 collinear touching neighbours of similar size), found the 3 circled faults (inner/outer strand beads painted green, R green strand gold over the shoulder) + 3 others; a 50/50 strand is reported only (art decides, --set) |
| Lit eye close-ups of several paints (owner review) | `scripts/qa/eye_sheet.py OUT.jpg --report R.json --paint a=A.npz b=B.npz --ppm 120 --yaws 0,-35,35`; body spots: `--spots name=x,y,z,halfw --front-d 0,1,0 --elevs 0,35` | C (2026-12-15) | saree bride, mala, white tee |
| Score a method on all accepted figurines | `scripts/qa/colour_bench.py run/table` (truth = accepted paint: weak at hairline / eye corners) | C | 11-12 figurines |
| Leak check | `scripts/autocheck.py` (report only; never `--fix` near eyes) | A | 7 jobs |
| Hair/brow edge wiggle + notches | `scripts/hair_edge_score.py` | A | cgr fds ssm |
| Thin parts | `scripts/fragile_gate.py` | A | cgr f70 ssm + family_portrait |
| Close-up sawtooth (what Orca shows) | `scripts/view_sawtooth.py` (pass `--views=-35,...` with `=`) | C | ssm (arg bug fixed by `=`) |
| Preview sheets from a 3MF | `scripts/preview_sheets.py` | A | cgs cgr tb wtj |
| 3MF check | `scripts/verify_3mf.py` | A | 30 jobs |
| READY file (tilt, pauses, support enforcer, 0.16 mm) | `projects/family_70th_birthday/color/tools_ac/tilt_project.py` | A | 7 jobs |
| Useless colour changes from HIDDEN paint (READY step, after tilt_project, before check_ready) | `scripts/change_reduce.py READY.3mf --report-only [--gcode-before plate_1.gcode]`; write only when the report shows `hidden_only` slots > 0: `-o OUT.3mf --renders DIR --swap 3=HEX ...` (repaints hidden triangles in place, byte-level; selftest `selftest_change_reduce.py` 19/19) | C (new 2026-12-15) | krishna READY-2: 0 hidden-only (head, layer) slots of 2,588, 0 changes saved (1,749 -> 1,749, check_ready PASS); kurta boy 0/1,371, saree bride 0/2,962, groom 1/2,819. The G-code head sets match the SURFACE paint (krishna 2,556 printed vs 2,588 painted slots): changes are forced by visible colour; the time lever is the prime tower (RULES 5.16b). Numbers: `projects/krishna_flute_seated/ready3/REPORT.txt` |
| READY check (pauses + layers, one slice) | `scripts/check_ready.py --expect Z:HEAD` | A | cgs cgr f70 fds |
| Glue caps / split pinches | `scripts/f1/cap_fill.py --mode all`, `.../tools_ac/split_pinch.py` | A | cgs cgr fds / cgr f70 fds |

## Job-local tools that passed on >= 3 models (copy from THIS path)
| Step | Script (newest passing copy) | Status | Passed on |
|---|---|---|---|
| Face-frame camera (look along -normal, glasses hidden) | `projects/couple_green_saree/color_r1/face/ffcam.py` (identical in 4 copies) | A | cgr fds ssm |
| Face-frame height map (a, b, h per pixel) | `projects/couple_green_saree/color_r1/face/hmap.py` (identical in 4 copies) | A | cgr fds ssm |
| Close-up renders, flat filament colours + grey sculpt | `projects/couple_green_saree/color_r1/rv.py` (edit HEX/NAMES only) | A | cgr fds ssm |
| Quick 8-yaw + face sheet | `projects/seated_sweatshirt_mala/color_r1/tools/look.py` | A | cgs fds ssm + family_portrait |
| Embree ortho close-ups | `projects/couple_green_saree/color_r1/glasses/raycam.py` (identical in 3) | A | f70 cgr + family_portrait |
| Base labels (Lab graph cut, cheap on creases) | `projects/seated_sweatshirt_mala/color_r1/s1_label.py` (edit prototypes/rules) | A | cgr fds ssm |
| Plan before colouring with designed features | `projects/seated_sweatshirt_mala/color_r1/plan_check.py` | A | cgr fds ssm |
| Relief map (height above smoothed self) | `projects/couple_green_saree/color_r1/work/relief.py` | A | cgs cgr wtj ssm |
| Designed smooth line on a boundary | `projects/couple_gown_sherwani/color_r8/csmooth.py` (+ `r6.py`) | A | cgs cgr fds ssm |
| Semi-real eyes on the sculpted opening | `projects/couple_green_saree/color_r1e/e2_eyes.py` (bride: `color_r1g/g1_design.py`) | A | cgr fds ssm |

## Proven on 1-2 models (reuse when the case matches)
| Step | Script | Status | Passed on |
|---|---|---|---|
| Skin on the sculpted lash shelf, from the hero view and the face front (owner r3f "skin colors on lashesh"; came back in r3k) | `scripts/qa/lash_shelf.py IN.npz FRAMES.json WHO --view 0,-1,0` (FAIL > 0.15 mm2 visible skin on the thin lash blades; fixtures couple bust bride r3f / r3k FAIL, r3g / r3i / r3l PASS) |
| Designed SOLID beard / moustache outline (owner wants no skin pockets at the mouth corners, one lip line, matching sides) | `scripts/beard_outline.py IN.npz SPEC.json OUT.npz --sheet` (spline through control points in one camera, nearest-visible-sample labelling so no side seams, mirror report; r3i: also the general 'designed region' tool for brows, lash envelopes, hairlines, teeth ends, cloth edges: `polygon`, closed `curve`, `offset` band (hair one side / skin the other side of ONE line), `invert_of`+`box`, label list in `from`, per-region `reach`, and `cut: true` = split coarse triangles along the outline (watertight); spec `own_pixel` (seen faces decided by their own pixel: needed on lid margins); `selftest_beard_outline.py` 22/22; example specs `projects/couple_bust_glasses_saree/color_r3h/tools/h1_spec.json`, `color_r3i/tools/i1..i4*.json`, eyes on a sculpted iris disc `color_r3k/tools/k4_eye_{l,r}.json` + `eye_opening.iris_discs` / `check_iris` (RULES 4.10)) | B | couple bust r3h groom, r3i bride face + neckline + groom (renders, waiting for the owner) |
| Brows: natural width + sculpted bevel + smooth outline (only if the art brow is >= ~0.7 mm, no glasses within 0.8 mm, no slivers; FAILED on cgr r1i: 2.5x too wide) | `Codex-figurine/neon works/family-00025-v7/05_build_v10_polish.py` step 3 (0.35 mm wrap + top shelf 0.68 mm, n_z > 0.45, 0.95 mm off other black) + `06_build_v11_macro_hairlines.py` `smooth_binary_contour` (14 passes, 1.35 mm halo, exact zero-contour split) | C | family of 3 #00025 (printed) |
| Brows: designed ART-width band (signed-distance field to a drawn curve on the pad's upper edge) + `pipeline/conforming_cut.py` (DEFAULT for thin art brows) | `projects/couple_green_saree/color_r1i/i1_seed.py` + `i5_groom_cut.py`; bust `seated_sweatshirt_mala/color_r1b` | B | cgr groom r1i (0.67 mm, art 0.65-0.86), ssm r1b (pending) |
| Brows on the WHOLE sculpted plateau (only when the art brow is as wide as the pad) | `projects/couple_gown_sherwani/color_r8/s_brows2.py` (+ relief, hmap, r6) | B | cgs (4 brows), cgr r1h (running) |
| Earrings / medallions by shape | `projects/couple_gown_sherwani/f1/claude_parts/sp_earring.py` | B | cgs cgr |
| Pixar face design on a front camera | `projects/white_tee_jeans/color/tools/design_fig.py` + `grow_features.py` + `protect_fig.py` | C | wtj (owner OK in 1-2 rounds) |
| Glasses strength | `.../family_70th_birthday/color/tools_ac/deepen_frame.py` (`--depth-level` = deep only on level rims, 2026-12-17), `color/glasses_fuse/fuse70.py`, `tools_ac/block_lens_supports.py` | B | f70 cgr |
| Coordinator close-up sweep | `projects/couple_green_saree/color_r1d/coord_sweep.py` | C | cgr |
| Bead necklace / mala by sphere fit | `projects/seated_sweatshirt_mala/color_r1/s2_mala.py` | C | ssm (59 beads, rms 0.098) |
| Whole-body clay-vs-paint check (magenta sheets, HOLD exit 2, circle fixtures) | `scripts/clay_check.py` | B (new 2026-12-14; 1 model) | cgr groom li trial |
| A-Z automatic reviewer (one HTML + qa.json: islands, strands/necks, edge roughness, eyes, sawtooth close-ups, hidden zones, clay, decoded 3MF, G-code as printed, regression lock); run BEFORE renders go out | `scripts/qa_az.py model.npz OUT --palette ... [--3mf] [--gcode --sliced --placement] [--accepted]`; calibration `cd scripts; python -m qa_az.calibrate --sweep` (`scripts/qa_az/CALIBRATION.md`) | C (new 2026-12-14) | calibrated on 106 owner circles (cgs r5-r8, fds r1/t12/t13, cgr li/k3, ssm r1c; accepted cgs r8, fds t14, ssm r1i, f70 r15): 74 % caught, 34 in the top-20 spots; a ranked review list, NOT a gate yet (accepted parts carry 127-380 spots); misses = whole-region wrong colour + feature shape vs design (needs `--art`) |
| Wrong-colour / leak detector, ONE reusable tool (island, halo, strand, texture vs label, band break, jagged; declared allow-list; `--circles` owner-rule mode; `--truth-after` scoring; `--findings-json` bench schema) | `scripts/qa/wrong_colour.py model.npz OUT --job JOB.yaml [--tex ...] [--declared ...]`; owner hand paint -> truth: `scripts/qa/owner_paint_truth.py OWNER.3mf OURS.npz AFTER.npz` | C (new 2026-12-14) | real truth: groom owner repaint 13/29 regions (79 % of area) at the gate, bride 16/28 (65 %), the 3 saint circles at the gate; Codex synthetic bench 30/36; precision ~32 % -> a ranked review list, NOT a hard gate yet; 20-40 s per model |
| Texture -> palette labels, one command (rules as data: allowed colours, zones, forbidden boxes, prototypes) | `scripts/auto/auto_colour.py part.npz out.npz --job JOB.yaml --tex raw.npz --rules rules.json [--cleanup ...] [--check DIR]` | C (new 2026-12-14) | reproduces the saint s3_label at 99.99 % and the couple v8 s1_label at 99.97 % of area, in 8-17 s |
| Learning layer for both tools above (LightGBM, palette-agnostic (face, colour) rows; fault ranker on wrong_colour findings); flags `auto_colour.py --ml`, `wrong_colour.py --ml / --ml-dump` | `scripts/ml/` (`train.py` commands in `scripts/ml/README.txt`; models in `scripts/ml/models/`, never pushed) | C (new 2026-12-15, default OFF) | leave-one-figurine-out on 13 figurines: colour ML wins on the elf (+7 pt of area), ties cgs / family / mala / white tee, loses on the saree (-2 to -6 pt), serpent (-2.7), football / kylo / saint (-0.5 to -1); fault ranker AUC ~0.5 on hold-out = not a gate. Remap jobs (teal: art teal, owner chose Army Green) are evaluated, never trained on (they poisoned the saree by 25 pt). Numbers: `scripts/ml/CHECKPOINT.txt` |
| Dense -> light mesh colour transfer | `scripts/f1/transfer_cut.py`, `scripts/f1/carry_mask.py` | C | cgs |
| Gemini-style face trace | `scripts/face_trace_gemini.py` | C | cgr |
| Codex wedding flow (texture -> U1 tools) | skill `wedding-figurine-u1` (`../Codex-figurine/wedding-u1-skill`, PLAYBOOK.md) | C | Codex wedding couple |

## GAPs (new code allowed here; add a row when it works)
| Gap | Seen on | Note |
|---|---|---|
| SOLVED: iris outline polygonal on a ~0.22 mm mesh | ssm r1 -> r1b | `decal_refine.refine()` 2 levels in the eye window + conforming_cut + mean-vertex labels (`seated_sweatshirt_mala/color_r1b/b1_fix.py`): lash notches 7 -> 0 |
| SOLVED: nape hair edge (it is hair|skin) | ssm r1 -> r1b | Gemini `smooth_binary_contour` 6 passes, 1.35 mm halo, only > 20 mm behind the face plane: notches 6 -> 0 |
| Neckline rib traced to its crease | ssm r1 | |
| Art-thin brows on a thick sculpted pad | cgr, ssm | owner picks: whole pad vs designed thin band on the pad  cgr 2026-12-12 owner: "trace the geometry and color as we do" = WHOLE pad, finished with crease min-cut + csmooth (`projects/couple_green_saree/color_r1j/j1_maps.py`..`j3_cut.py`; bride wiggle 0.267 -> 0.101). Single-projection crease cut FAILS on mala beads, step-shaped hems, necklines (r1j k7: 17/25 reverted). |
| One shared library for the copied tools (palette from JOB.yaml) | all | the copies above differ only in palette constants; merging them is the next speed-up |

| SAM 2.1 object lift (C13) | `projects/family_70th_birthday/color/sam_lift.py`, `apply_sam.py`; Gemini `Codex-figurine/neon works/pipeline/sam2_lift.py` | family 70th r9, Gemini couples | needs torch (reinstall 2026-12-10) |
| First body colours from the texture (names by SAM 3) | `scripts/auto/partmap.py` + `partmap_masks.py`; score `scripts/qa/partmap_score.py`; `docs/PARTMAP.md` | couple bust 6.6 % wrong, gown couple 5.1 % (held out) | NEW 2026-12-17, 2 models, not yet used on an order; body only, the face step always follows |
| Anime sculpted eyes (C2c, docs/ANIME_METHOD.md) | `projects/anime_elf_staff/work/tools/`: a9_clay.py (sphere + brows), a11_eyes.py, a12_merge.py LOWB=99, a13_restore3d.py --fix, a10_islands.py, a14_fix2.py, a15_corner.py, a12_check.py, a13_render.py | anime_elf_staff A9-A15 (owner "workable") | 1 model only: copy and change numbers; make one chain script on the next job (T7) |
| Clay vs colour picture for owner questions | `projects/anime_elf_staff/work/tools/chest_q.py` (CLAY / NOW panels; add a red line) | anime chest/shoulder question | |
| Bare / spilled strip between a paint edge and the clay fold, with repair | `scripts/qa/bare_edge.py` | family of 4 2026-12-17 (found the owner's circle: 1.09 -> 0 mm2) | MUST, every head, every round (PROVEN B1c) |
| One colour edge that must sit in a sculpted fold (cuff, neck, tooth, lash corner, mouth lining) | `scripts/fold_pick.py IN OUT VIEW.npz "panel r=3 b=0.3 1@px,py;.. 6@px,py;.."` on a zoom made by `projects/scarf_lady_labrador/split8/zoom.py` | scarf lady 2026-12-22 (about 20 spots, each right in 1-2 tries) | after bare_edge --fix, for what it leaves |
| Where would a mug / arm / neck snap, and how thick is it there | `scripts/qa/weakest_cut.py MESH "name:ax,ay,az,r:bx,by,bz,r:box"` | scarf lady 2026-12-22 | when fragile_gate flags a big feature |
| Orca says "Potentially lost branch": does anything print on air? | `scripts/qa/float_check.py plate_1.gcode` | scarf lady + dog 2026-12-22 | whenever check_ready prints that WARN |
| Snapmaker cloud download is stuck: copy the G-code straight to the U1 | `scripts/match_loaded.py` (colours in the order of the loaded spools) -> check_ready + readback -> Moonraker upload with print=false (SESSION_LOG 2026-12-22 19:05) | family-4 mom 2026-12-22, 31 s | only when he asks to send over Wi-Fi; he starts it |
| New website order -> size, base text, dates, approved render | `scripts/pull_orders.py` | orders 50, 52, 53 (2026-12-22) | MUST, first step of every order |
| Clock time of each pause, corrected with real prints | `scripts/pause_time.py` (`--at LAYER HH:MM`) | saint 2026-12-17 (1 print) | MUST for every pause time told to the owner or the website |
| Leak check before a print file (clay beside paint, all heads, above + below, body) | `scripts/qa/leak_sheet.py` | three men 2026-12-17 | MUST, every print file (RULES 6.6b) |
| Uncoloured hair tips, brow ends / tails, rim edges | `projects/birthday_dad_three_men/ready/c1_trace.py` (+ `gridzoom.py` for the 1 mm grid): outlines traced on the clay, conforming cut, short wall growth (<= 0.22 mm) | family of 4, three men | traced by hand per model; ~6 min per run |
| Thin glasses rims / free arm | `projects/birthday_dad_three_men/ready/s2_rims.py` | three men | rims 0.45 -> 1.1 mm wide outward; arm as a beam into the head |
| **Start of a Pixar colour job** (all tools of the last good job, with a list of the numbers to change) | `scripts/quick_start.py NEW_JOB --from couple/solo/group`; `docs/QUICK_PIXAR_RECIPE.md` | three men, family of 4, kick girl, beach couple (2026-12-17) | DEFAULT for Pixar |
| One face script for every head (head frame + 1 mm clay grid) | `projects/beach_couple_wave/color_r1/tools/heads.py`, `fgrid.py`, `f_face.py`, `d_lash.py` | kick girl, beach couple | |
| Can the glued part really be slid in? (every split model, before any print file) | `scripts/qa/joint_path.py A.npz B.npz` ; fix `scripts/qa/joint_relief.py A B OUT --dir el,az` (exact cut + 0.12 mm gap) | saree couple print failed without it, bust pair PASS with it (2026-12-18) | MUST, with glue_fit |
| Colours that will really print (paint codes + pause changes at the tilted height) | `scripts/qa/readback.py READY.3mf MESH.npz --heads "..."` | bust groom, beach couple: 0.00 mm2 wrong | MUST, every READY file |
| Hanging earring made strong, hidden from the front | `projects/couple_bust_glasses_saree/ready/a6_keel.py` (extrude backwards, inset plate, spine, link bar) | bust bride 2026-12-18 | never a visible block, never lean the jewel back |
| Repaint one small area along an outline traced on the clay | `scripts/auto/retouch.py look / apply` | beach couple brows + tooth | |
| Fewer triangles without touching colour edges | `scripts/light_mesh.py IN OUT TARGET` | bust pair, beach couple | |
| Exact glue-joint test (boolean; with side play) | `scripts/qa/joint_exact.py A B --dir el,az --play .1` | bust pair 2026-12-18 (found a ridge the grid test missed) | MUST after joint_relief |
| Split model: make every joint go together, no sanding (ONE command) | `scripts/qa/glue_ready.py PART.npz ... --names a,b --out DIR --printed a` (joint_path -> joint_relief on the unprinted part -> joint_exact -> joint_path, every joint) | family of 4 2026-12-18 (3 joints 0 ways in -> PASS), bust pair | MUST before the READY files of any split model (RULES 5.14d) |
| Fast reading of print files and G-code | `scripts/fast3mf.py` (used by mesh3mf.read_3mf, fragile_gate, support_touch, readback, block_lens_supports) | `selftest_fast3mf.py`: identical on 5 files + 3 G-codes | automatic |
| All READY checks side by side | `scripts/ready_checks.py READY --npz M --out DIR --expect ... --heads ... [--glue-with PARTNER.npz ...]` | bust bride 2026-12-18: 149 -> 87 s | use instead of calling the checks one by one. SPLIT parts: `--glue-with` runs glue_fit + joint_path per partner; a part with glue caps FAILS without it (owner 2026-12-18) |
| Send a file = update the website + print_files.json | `scripts/publish_file.py set KEY FILE --printer ...`; `publish_file.py check` | 2026-12-18 | MUST for every sent file |
| What the U1 is doing now (read-only) | `scripts/printer_status.py [--gcode plate_1.gcode]` (Moonraker GET, address in ~/.config/yours3d/printer.env) | boy 2026-12-18 | pause clock from the LIVE layer |

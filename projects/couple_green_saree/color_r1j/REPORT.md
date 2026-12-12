# couple_green_saree r1j: brows = whole sculpted plateau, finished clean (worker, 2026-12-12, renders only)

Checkpoint (~20 min, 15:59): maps (j1), crease min-cut outlines (j2) and cuts (j3) done for all 4 brows; bride hook
gone, groom L inner-end wedge/knob gone (needed a post-csmooth clip), 0 open / 0 non-manifold edges both. Next: checks,
hero, phase 2.

## Phase 1: brows (started 15:48, phase 1 done 16:05)
Outputs: `work/groom_j.npz`, `work/bride_j.npz` (keys v f l cap src, part frame, same as r1h input), protect masks
`work/<who>_j_eye.npy`, `work/<who>_j_frame.npy` (carried bit-exact through every cut), `work/<who>_j_parent.npy`
(face -> r1h face). Renders `renders/j_<who>_<R|L>_brow.png` (grey | r1h | r1j at yaw 0, +-35, +-60, 35 above/below,
60 px/mm), `renders/j_<who>_front.png` (art | grey | r1h | r1j), `renders/j_hero_studio_apricot.png` (Blender studio,
front, Apricot skin).

### Method (C1 + C5, reused tools; model-specific code only for the outline)
1. `j1_maps.py` (T0): per brow the r1h height-map frame (hmap.Proj along the brow paint's normal, 50 px/mm, glasses
   hidden), relief above the thin-plate base (s_brows2 recipe), crease = blurred Laplacian (0.04 mm). Grey-clay maps
   `work/maps_<name>.png`. All 4 pads have a clear closed foot-crease ring except where the groom pads meet the frame.
2. `j2_design.py`: min-cut on the crease = watershed of the crease map between an inner marker (pad core: relief >
   0.45 x plateau, inside the r1h brow + 0.3 mm, kept INSIDE the ridge: crease < 1.0, eroded 0.06 mm) and an outer
   marker (core + 0.45 mm, hair, eye protect, frame); outline smoothed along its arc length (sigma 0.40 mm, closed).
   Sheets `work/design_<name>.png` (r1h red, core green, r1j cyan).
3. `j3_cut.py`: relief.paint_h with the s_brows2 constants (t0 = max(0.05, 0.12 x plateau), m_out 0.03, m_in 0.25,
   ring 0.5, deep 0.8) on the outline grown 0.08 mm (the foot ring follows the steep wall); r1h brow paint and any
   other black projecting into the brow zone (B + 0.5 mm, below hair height) -> skin outside; then csmooth sigma 0.35
   (color_r8/csmooth.smooth_line, this brow's chain only, artefact 0.05); then a clip (black > 0.25 mm outside the
   outline -> skin); specks < 0.3 mm2 with the eye protect + 0.4 mm and frame kept.
4. hair_edge_score -> OK, no flags, so face_trace --polish-only was not needed (not run).

### Per brow (painted brow measured in its own height map; mm, mm2)
| brow | r1h len / mean w / max w / area | r1j len / mean w / max w / area | art (r1h measure) |
|---|---|---|---|
| groom R | 5.91 / 1.23 / 1.56 / 7.28 | 6.09 / 1.09 / 1.36 / 6.61 | visible 4.7-6.0 long, 0.65-0.86 wide (rest behind the frame) |
| groom L | 6.07 / 1.22 / 1.66 / 7.43 | 5.56 / 1.04 / 1.24 / 5.80 | same |
| bride R | 5.05 / 0.84 / 1.27 / 4.26 | 4.97 / 0.91 / 1.33 / 4.54 | 5.0-5.5 long, 0.36-0.48 wide, arched |
| bride L | 4.12 / 0.96 / 1.58 / 3.96 | 4.65 / 0.90 / 1.11 / 4.18 | same |
Same weight L vs R (L/R): groom mean width 0.96 (r1h 0.99), area 0.88 (the L pad is 9 % shorter in the sculpt);
bride mean width 0.985 (r1h 1.14), area 0.92 (r1h 0.93), max width 0.83 (R pad is wider at its inner end in the
sculpt). The traced outline = the sculpt, so the remaining L/R differences are the pads' own.
Pads are still ~2x the art width (bride) / ~1.3-1.6x (groom): whole-plateau rule as the owner asked (row 80), not the
art width.

### What changed vs r1h (fixes 1-5 of the brief)
1. Bride L tail hook: gone (outline on the foot ring; the hook was paint on a faint lower bump outside the ring).
   Bride R: outer end now tapers on the ring; lumps gone (bride brow wiggle 0.267 -> 0.101 rad/mm, max local wiggle
   1.016 -> 0.398, rms 0.0169 -> 0.0079 mm, hair_edge_score brows zone).
2. Groom L lumpy top / knob: top on the crease (first try had a 0.27 mm lump above the crease: the core crossed the
   ridge on the steep wall and flooded down its outer slope -> fixed by keeping the core inside the ridge); the inner
   end wedge/knob (0.36 mm2 of r1e paint at |a| < 1 mm, outside the r1h brow box) -> skin.
3. Groom R inner end no longer runs to the nose bridge: rounded on the pad's end crease.
4. Groom frame: frame faces fixed, frame mask carried bit-exact, 0.0 mm2 changed on frame/eye faces. The pad still
   meets the frame top (sculpt, allowed by the brief); no paint below the pad foot.
5. Edges = foot crease + csmooth 0.35; L/R weights reported above.

### Checks (phase 1)
| check | groom | bride |
|---|---|---|
| autocheck (gate settings, color_r1/leaks.py) | 405 findings, 10 >= 0.5 mm2, 0 undeclared | 373, 4, 0 undeclared |
| hair_edge_score --style semi_real | OK, 0 flagged (brows zone 2.6 mm seen: glasses hide the rest; wig 0.153 -> 0.080) | OK, 0 flagged, brows notches 0 |
| open / non-manifold edges | 0 / 0 | 0 / 0 |
| bodies (before -> after) | 6 -> 6 | 1 -> 1 |
| changed outside the brow boxes | 0.0 mm2 | 0.0 mm2 |
| changed on eye protect / frame | 0.0 mm2 | 0.0 mm2 (bindi, nath: label never in `may`) |
| changed inside the boxes | 4.02 mm2 (skin->black 0.83, black->skin 3.19) | 2.13 mm2 (skin->black 1.46, black->skin 0.66) |
Files: check/final_j.json, check/undeclared_j.json, check/hair_<who>_j.json, check/checks_j.log.

### What failed (phase 1, with numbers)
- j2 v1 (core = relief > 0.45 plateau only): groom L top lump 0.27 mm above the crease, area 7.20 mm2 vs 5.14 after
  the fix.
- j3 v1/v2: groom L inner-end wedge stayed black: v1 the paint was outside the r1h brow box (|a| < 1); v2 added it to
  the old paint but csmooth's band field past the OPEN chain's end (chain ends on the frame) gave it the black side's
  sign again; v3 clip after csmooth (0.25 mm2 to skin) fixed it.

## Phase 2: leaks + colours follow geometry, both people (coordinator brief, owner 2026-12-12; started 16:06)

Checkpoint (+20 min, 16:20): autocheck 0 undeclared on j (groom 405 / bride 373 findings); colour_cleanup despeck with
protect (eyes, frame, brows, red face, nath, jewel gold above z 118 / 100) -> j2s (groom 0.25 mm2 in 11 patches, bride
0.93 mm2 in 7); view_sawtooth on j: groom face PASS, groom hands 4 spots 0.088 mm2, bride face 7 / 0.083, hands 2 /
0.024, arms 8 / 0.25; k1 height-map edge audit running (bride) / queued (groom); k7 crease fixer tested on 6 spots
(groom mala + cuff + bride pallu moved onto the crease; stole border and back hand have no crease -> refused).

### Phase 2 outputs (renders only; no export, no gate slice, no READY: T5)
- `work/groom_j2.npz`, `work/bride_j2.npz` (keys v f l cap src, part frame, same as the inputs) + `work/<who>_j2_eye.npy`,
  `_frame.npy`, `_protect.npy` (eye | frame | brows | red face | nath grown 0.4 mm, + jewellery gold), `_parent.npy`
  (face -> r1h face), `_parent_prev.npy` (face -> j2s / j face). Chain: j (phase 1) -> j2s (k4 despeck) -> j2 (k7
  crease fixes). Brows identical to j (same per-brow numbers, check/final_j2.json).
- Sheets: `renders/k_fix_<who>.png` (every kept fix: grey | j | j2 at 3 yaws round the spot, 60 px/mm),
  `renders/k_fix_handgold_bride.png`, `renders/k_specks_<who>.png` (despeck patches), `renders/k_saw_groom.png`,
  `renders/k_bspots_bride.png`, `renders/k_misc_<who>.png` (suspect skin pieces: all real geometry, nothing to fix),
  B4 sweep `renders/sweep_j2/<who>_z<band>_y<yaw>_e<el>.jpg` (grey | flat Apricot, 40 px/mm, 50 mm bands, yaw 0 / +-30
  / +-60 / +-90 / +-120 / +-150 / 180 + 35 above / below) and overviews `renders/sweep_j2_<who>_z<band>_sheet.jpg`.
- Fix pictures in the projection (height | crease | before | after): `work/cfix_<who>_<spot>.png`, all tried ones in
  `work/cfix_all_g.png`, `work/cfix_all_b.png`.

### Phase 2 tools (in color_r1j/, model-specific code allowed by the owner)
- `k4_specks.py` = scripts/colour_cleanup.py `despeck` with the job's cleanup.json + per-face protect (above). C9.
- `k1_edge_audit.py` (B4 / C1 automated): per view a GPU height map; crease = blurred Laplacian (the brow settings);
  every colour boundary pixel facing the camera is ON (<= 0.3 mm from a strong crease), OFF (0.3-0.8 mm: a crease runs
  next to it but the colour is not on it) or NO-CREASE (designed line). 4 z-bands x (12 yaws at el 0 + 6 yaws at el
  +-35) per part, 40 px/mm; OFF runs >= 1 mm merged in 3D -> spot list.
- `k7_crease_fix.py` (C1 / C5 / C6 for 2 labels): the brow method per spot: local height map along the spot normal,
  watershed min-cut on the crease between the a / b pixels outside the window, mask Gaussian 0.12 mm, relief.paint
  conforming cut (watertight), csmooth 0.35 on the moved chain (skipped when it would move the line > 0.15 mm), specks
  < 0.05 mm2. Refuses a spot when the new line does not reach a crease (> 2.0) or is not stronger than the old line.
  mode "smooth" (no crease: Gaussian 0.25 mm designed line) for the groom's hand on the bride's shoulder.
- `k8_t10.py` (T10): mm2 changed per named fix vs j; anything else = "unnamed" (must be 0).
- `k5_spots.py` crops, `k6_sweep.py` B4 sheets, `k3_sawtooth.sh` + `k9_wf.py` view_sawtooth, `k10_summary.py` numbers.
- `scripts/f1/relief_lock.py` NOT run: it relabels whole faces and must run before the contour split (its docstring);
  on these already-cut meshes it would put the saw back on every jewellery edge. The jewellery / bangle / border edges
  were tested by shape instead (k1 crease of the relief foot, k7 min-cut on it): never by texture colour.

### Phase 2 findings (spot = part frame mm; "k1" = height-map edge audit, "saw" = view_sawtooth, "ac" = autocheck)
| # | spot | what | fixed? | before -> after | render |
|---|---|---|---|---|---|
| 1 | groom mala z 145-146 (-5.1..-5.4, -0.0..-0.8) | skin flecks on the white / gold beads (saw 0->3 0.038 + 0.019 mm2) | yes, despeck (k4) skin->gold 0.25 mm2 in 11 patches | saw hand_front 3 spots 0.065 mm2 -> 1 spot 0.008 | renders/k_specks_groom.png, k_saw_groom.png |
| 2 | groom right cuff (-13.8, -16.1, 136.0) | white / gold edge waves off the cuff ridge (saw 2->3 0.008; k1 OFF) | yes, k7 crease + csmooth 0.35 | crease at line 3.1 -> 4.5; 0.62 mm2 | renders/k_fix_groom.png row 1 |
| 3 | groom hand on bride's shoulder (28.4, 17.9, 156.7) | skin spikes into the white (saw 0->2 0.023) | yes, k7 smooth (no crease: designed line) | saw hand_shoulder FAIL 0.023 -> PASS 0; 0.21 mm2 | k_fix_groom.png row 2 |
| 4 | groom feet / dhoti hem (-21.6, 20.5, 16.4), (-32.4, 9.8, 20.3) | gold / green edge 0.37-0.45 mm off the border relief (k1 4.7 + 4.3 mm runs) | yes, k7 crease | crease at line 0 -> 9.6 / 8.7; 1.91 + 1.91 mm2 | k_fix_groom.png rows 3-4 |
| 5 | bride pallu over the L arm (25.7, -13.3, 125.2) + (26.8, -13.6, 130.2), (1.8, -6.4, 128.1) | red sliver inside the green, spikes on the green / red fold edge (saw 5->4 0.095 + 0.033 + 0.022 + 0.065) | yes, despeck (green->red 0.436, red->green 0.193) + k7 crease | saw arm_L 6 spots 0.236 mm2 -> PASS 0; crease 8.1 -> 9.9 | k_fix_bride.png row 1, k_specks_bride.png |
| 6 | bride (41.4, 3.8, 138.5) | skin island inside the red (colour_cleanup speck) | yes, despeck skin->red 0.294 mm2 | bride ac: 8 findings gone (1.107 mm2), 21 new tiny ones (0.096 mm2, micro islands at the hand-gold cut edge) | k_specks_bride.png |
| 7 | bride L hand bangle foot (35.0, -16.9, 114.5) | skin / gold edge 0.42 mm off the bangle foot (k1 3.45 mm run) | yes, k7 crease | crease 0 -> 9.8; 2.43 mm2 skin->gold | k_fix_handgold_bride.png |
| 8 | bride hem (24.8, -2.4, 10.5) | gold / red border edge off the relief | yes, k7 crease | crease 4.3 -> 9.7; 0.18 mm2 | k_fix_bride.png row 3 |
| 9 | groom stole front edge, z 74-107 (-12.1..-14.2, -10.0..-10.4) | white / green edge 0.43-0.78 mm off a crease (k1: 20.9 + 14.7 + 4.0 + 2.9 + 2.9 + 2.6 + 2.2 + 2.0 mm runs) | NO: k7 refused 5 windows (line never reached a crease: 0.0-0.5 < 2.0). Probably a step (the stole lies on the kurta): the crease k1 sees is the step lip, which one projection along the normal does not resolve | open | renders/sweep_j2_groom_z1_sheet.jpg, sweep_j2/groom_z1_y+30_e+0.jpg |
| 10 | groom stole at the chest (-15.5, -7.6, 144.8) | white / green edge off the crease | tried, REVERTED: on the crease (0 -> 9.9) but ac found 2 new green strands on the white (0.56 + 0.38 mm2, undeclared) | j2 kept the j2s line | check/autocheck_groom_j2_with_stole_chest.json, work/cfix_groom_g_stole_chest.png |
| 11 | groom mala bead outlines (-5.4, -0.7, 145.2) | gold / white edge not on the bead spheres | tried, REVERTED: on the outlines (4.2 -> 9.6) but new gold slivers on the white at the grazing bead sides | open (C6 relief trace for the mala next) | work/zoom_mala.png |
| 12 | groom collar front button (-16.3, 0.2, 167.7), shoulder border (-30.5, -10.0, 160.6) | white / gold off the relief | tried, REVERTED (new gold flecks round the button; a white sliver inside the gold) | open | work/cfix_all_g.png |
| 13 | groom back stole (-14.7, 31.3, 65.6), (-2.6, 26.1, 67.7); feet (-23.1, -5.5, 19.0), (-18.5, -4.1, 26.3) | white / green, gold / green off the relief | tried, REJECTED on the projection picture: ragged (fabric weave creases) / a step where the window ends | open | work/cfix_all_g.png |
| 14 | groom collar back z 172-174 (-17.4, 11.8, 173.7), (-20.3, 4.6, 173.2), (-23.7, 10.7, 171.9) | white / gold 0.6-0.7 mm off (k1 7.3 + 5.5 + 3.2 mm) | NO: k7 refused (no crease reached) | open | sweep_j2/groom_z3_y+180_e+0.jpg |
| 15 | bride back green / red z 135-149 (37.6-40.0, 11.6-12.2) | 0.41-0.73 mm off (k1 10.9 + 9.4 + 9.1 + 8.9 + 4.5 + 3.7 mm) | NO: k7 refused (no crease reached, 0.0-0.7) | open | sweep_j2/bride_z2_y+150_e+0.jpg |
| 16 | bride blouse neckline skin / red (8.7, -6.3, 157.9), (7.1, -4.1, 160.6) | 0.37-0.44 mm off (k1 9.7 + 4.7 + 2.1 + 1.5 mm) | tried, REVERTED: red slivers and specks left in the skin | open | work/cfix_all_b.png, k_fix_bride (first version) |
| 17 | bride bangles gold / green (30.4, -20.9, 110.1), (29.1, -22.7, 114.9), back necklace (17.0, 10.1, 156.9), hem (14.4, 7.5, 7.7), (25.6, 2.0, 9.3) | off the relief 0.36-0.50 mm | tried, REJECTED: step where the fix window ends (crease farther than the window) | open | work/cfix_all_b.png |
| 18 | bride hand / pallu edge (14.0, -19.8, 109.0) | green / skin spikes (saw 4->0 0.010, 3->4 0.014) | tried, REJECTED (lump at the gold / green junction) | saw bride_hands 2 spots 0.024 unchanged | work/cfix_bride_b_handfab.png |
| 19 | bride face | saw 7 spots 0.083 mm2: bindi is a 7-sided polygon ~0.6 mm (5 spots; facets 0.25 mm, under the 0.4 mm nozzle), lash flick tip, earring bead gaps | NO: protected designs (T10) | unchanged | renders/k_bspots_bride.png |
| 20 | hair sides (groom (-1.2, 0.0, 190.7); bride (25.0, 1.5, 174.8)) | skin / black 0.44-0.48 mm off the hair mass edge (k1) | NO: hair edges accepted earlier, hair_edge_score OK -> left (T10) | unchanged | work/cfix_all_g.png, cfix_all_b.png |
| 21 | suspect skin pieces (bride 10.4 mm2 at z 54; neck piece; groom ankle, z 143) | checked by render | none: real geometry (skin under the saree fold seen from behind, neck between necklaces, ankle, hand) | - | renders/k_misc_<who>.png |
| 22 | bride ear / earring, both heads in all 14 sweep views | checked at 40 px/mm | nothing found: gold = the earring geometry, hairline on the hair mass | - | renders/sweep_j2_<who>_z3_sheet.jpg, work/zoom_ear_m90.png |

T10 (k8, j -> j2, check/t10_j2.json): groom 4.90 mm2 changed outside the brows (all inside named fixes: specks 0.25,
cuff 0.62, back hand 0.21, feet 3.82), unnamed 0.000 mm2; bride 4.70 mm2 (specks 0.93, pallu 1.15, hand gold 2.43, hem
0.18), unnamed 0.000 mm2. Eye / frame faces 0.0 mm2 both. Brows identical to phase 1 (check/final_j2.json). 0 open / 0
non-manifold edges, bodies 6 -> 6 / 1 -> 1.

### Phase 2 checks, before (j = phase 1 output) -> after (j2)
| check | groom | bride |
|---|---|---|
| autocheck (gate settings, color_r1/leaks.py, report only, never --fix) | 405 findings / 10 >= 0.5 mm2 / 0 undeclared -> 406 / 10 / 0 (8 new tiny islands 0.03 mm2 at the feet cut) | 373 / 4 / 0 -> 393 / 4 / 0 (8 gone 1.107 mm2, 21 new 0.096 mm2) |
| (j2 with the stole-chest fix, reverted) | 417 / 11 / 1 undeclared (green strand 0.56 mm2) | - |
| hair_edge_score semi_real | OK, 0 flagged; wig hairline 0.217 / back 0.250 / brows 0.080, 1 speck counted -> identical | OK, 0 flagged; wig hairline 0.068 / back 0.237 / brows 0.101, 0 specks -> identical |
| view_sawtooth face | PASS 0 -> PASS 0 | FAIL 7 / 0.083 mm2 -> same (bindi polygon, lash tip, earring: protected, row 19) |
| view_sawtooth hands | front FAIL 3 / 0.065 -> FAIL 1 / 0.008; on shoulder FAIL 1 / 0.023 -> PASS | hands FAIL 2 / 0.024 -> same (row 18) |
| view_sawtooth arms | - | arm R FAIL 2 / 0.015 -> same (0.008 + 0.007 mm2, not visible at 60 px/mm); arm L FAIL 6 / 0.236 -> PASS |
| open / non-manifold edges | 0 / 0 | 0 / 0 |
| changed outside named fixes (T10) | 0.000 mm2 | 0.000 mm2 |
Logs: check/checks_j2.log, check/checks_j2_groom.log, check/undeclared_j2.json, check/hair_<who>_j2.json, check/saw_j.log,
check/saw_j2.log, check/saw_j2_groom.log, check/specks_j2s.json, check/crease_fix_j2*.log / .json, check/t10_j2.json,
check/final_j2.json, check/edge_audit_<who>_{j2s,j2}.json.

### What failed (phase 2, with numbers)
- Mesh-only crease audit (`j8_crease_audit.py`, kept for the record, NOT used): a 30-iteration Laplacian band-pass
  measured cm-scale body shape, not creases; the normal-turn version was noise: smooth skin read a 90th-percentile max
  turn of 52 deg, the same as the brow edges. Replaced by the height-map audit (k1).
- k1 first version: 100 mm view squares (band half + 25 mm) = 16 M px per view, 36 views per band: the bride run hit
  its 15 min limit with no output. Fixed: square fitted to the part radius + cv2 morphology / distance transform +
  24 views per band -> 278 s (bride), ~8 min (groom).
- k7 on its own projection fails in 3 known ways (each seen in the renders, each fix reverted): (a) curved jewellery
  (mala beads): grazing bead-side faces get sliver cuts (new gold slivers on the white); (b) fabric edges that are
  steps (neckline, stole): slivers / specks of the other colour, or 2 thin strands (autocheck caught the stole-chest
  one: 0.56 + 0.38 mm2 undeclared); (c) a crease farther away than the window: the line jumps to it inside the window
  and steps back at its end (bangles, hems, feet). 8 of 25 tried windows kept; 17 rejected / reverted; 10 windows
  refused by the tool itself (line could not reach a crease > 2.0).
- First k7 run had no 3D limit: 4 skin faces under the bride's jaw, 7 mm from the neckline window, projected into it
  and turned red (0.0023 mm2, found by k8 as "unnamed"). Fixed: faces must also lie within rad + band + 0.5 mm in 3D.
- First despeck run (no grown protect): changed skin by the groom's eye corner (0.045 mm2 -> white), specks by the
  frame and skin -> gold at the nath. Fixed by growing the face-design protect 0.4 mm + a nath mask (C9).

### PROVEN rows (docs/PROVEN_METHODS.md)
| row | done? | evidence | reason / note |
|---|---|---|---|
| T0 grey clay first | done | j1 maps, every k7 window has a height + crease picture (work/cfix_*), every sheet has grey next to colour | - |
| C1 trace to the sculpt crease, designed line where none, render next to grey | partly | brows (phase 1) + 8 fixes on the crease / designed line; 17 tries reverted after render | biggest open edges (rows 9, 14, 15, 16) need a step-aware cut, not one projection |
| C5 hair / brows: min-cut + csmooth, hair_edge_score, face_trace --polish-only if flagged | done | brows phase 1; hair_edge_score OK both (identical j -> j2) | face_trace not run: nothing flagged; hair edges left (accepted, T10) |
| C6 jewellery by shape | partly | k1 / k7 use the relief crease only (never texture); hand bangle edge fixed (row 7) | mala, bangles, necklace back: k7 rejected; relief_lock.py not run (pre-split tool, see tools); mala relief trace is the next step |
| C7 borders and hems | partly | dhoti hem / feet x2, cuff, bride hem fixed on the relief | stole front edge, collar back, bride back border open (rows 9, 14, 15) |
| C9 protect masks, specks per person with them | done | k4 protect = eye, frame, brows, red face, nath (+0.4 mm) + jewel gold; per person | first run without the grown protect failed (above) |
| C10 cuts | done | relief.paint / csmooth conforming cuts, 0 open / 0 non-manifold both parts | export rules N/A (renders only) |
| T2 small rounds, crop renders >= 50 px/mm, 2 tries per method | done | k5 crops 60 px/mm, k7 test then one final run (+1 revert round) | - |
| T5 renders only, no slice / READY | done | no export, no gate --slice, no READY file | owner rule |
| T10 never undo accepted colour | done | k8: 0.000 mm2 changed outside named fixes; eyes / frame 0.0; brows identical; hair, bindi, nath, lashes untouched | - |
| B2 renders | partly | per-fix crops, 14-view sweeps per 50 mm band, phase-1 face / brow sheets + hero | no new hero / turnaround for phase 2 (colour changes are <= 2.4 mm2 each, invisible at hero scale) |
| B4 edge sweep >= 40 px/mm, all yaws + 35 above / below | done (renders) + automated list | renders/sweep_j2/ (both parts, 4 bands x 14 views, grey + flat Apricot, 40 px/mm); k1 lists every OFF edge (groom 85, bride 43 spots on j2s) | not every full-size sweep image was looked at by eye (overview sheets + k1 list + crops of the listed spots) |

### Edge audit (k1, B4 automated), share of boundary pixels per label pair, j2s (= j + despeck) -> j2
| part | pair | on crease % (j2s -> j2) | off 0.3-0.8 mm % | no crease % |
|---|---|---|---|---|
| groom | skin|black | 85.7 -> 85.7 | 14.3 -> 14.3 | 0.0 -> 0.0 |
| groom | skin|white | 51.8 -> 51.6 | 5.4 -> 5.5 | 42.7 -> 42.9 |
| groom | skin|gold | 68.8 -> 70.5 | 11.6 -> 9.4 | 19.7 -> 20.1 |
| groom | skin|green | 46.4 -> 43.5 | 37.3 -> 41.2 | 16.3 -> 15.3 |
| groom | white|gold | 75.6 -> 75.6 | 17.8 -> 17.8 | 6.7 -> 6.7 |
| groom | white|green | 44.6 -> 44.6 | 36.9 -> 36.9 | 18.4 -> 18.4 |
| groom | gold|green | 76.6 -> 77.3 | 16.0 -> 15.3 | 7.4 -> 7.4 |
| bride | skin|black | 86.1 -> 86.1 | 13.7 -> 13.7 | 0.2 -> 0.2 |
| bride | skin|gold | 95.4 -> 96.3 | 4.6 -> 3.7 | 0.0 -> 0.0 |
| bride | skin|green | 93.1 -> 93.1 | 6.9 -> 6.9 | 0.1 -> 0.1 |
| bride | skin|red | 73.5 -> 73.5 | 17.9 -> 17.9 | 8.6 -> 8.6 |
| bride | black|red | 50.9 -> 50.9 | 49.1 -> 49.1 | 0.0 -> 0.0 |
| bride | gold|green | 91.6 -> 91.6 | 8.4 -> 8.4 | 0.0 -> 0.0 |
| bride | gold|red | 88.6 -> 88.8 | 11.4 -> 11.2 | 0.0 -> 0.0 |
| bride | green|red | 69.9 -> 70.0 | 16.6 -> 16.5 | 13.5 -> 13.5 |

groom: OFF spots (count, total run mm) j2s (85, 215.7) -> j2 (85, 208.8)


Groom skin|green (1333 px, the ankle / hand edges) moved the wrong way by 3 points (~1 mm of edge) next to the feet fixes; everything else equal or better. The edge-audit numbers move little because 17 of 25 tried fixes were rejected after render; the open list is rows 9-18 above (groom 85 OFF spots 208.8 mm of edge, bride 42 / 123.4 mm, check/edge_audit_<who>_j2.json).

Phase 2 done 16:53 (box ~16:51 + the groom re-run after the stole-chest revert). Next round (not started): a step-aware edge cut for the stole front edge / collar back / bride back border / neckline (the k7 failure modes (b) and (c)), and the mala by a relief trace (C6).

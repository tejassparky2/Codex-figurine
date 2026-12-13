# couple_green_saree r1k: brows + eyes closer to the art (worker, 2026-12-13, labels only)

Checkpoint (~20 min, 21:53): inputs loaded (color_r1j/ready/final, groom 1,436,658 / bride 1,230,404 faces), masks
transferred from color_r1j/work/<who>_j2_{eye,frame,protect}.npy. Triangle size (k0_measure.py, work/k0_measure.json):
groom brows/eyes median edge 0.040 mm (p90 0.11-0.12); bride eyes 0.064 (white 0.040, lash 0.058), bride brows 0.103
(black 0.088, p90 0.28): bride brow is the coarse one -> the new brow edge is measured against the design line before
accepting. Plan: brows = band inside the old pad (black->skin only), groom anchored on the pad foot at the frame (a centred
band would leave a 0.1-0.2 mm skin sliver between brow and frame), bride centred; eyes = designed lids in the face frame.

## RESULT (22:23, ~50 min): STOP. Labels only cannot give a clean edge on these meshes. Not shippable, not for the READY patch.
The design (shape) is right, but every NEW line runs across the old long triangles inside the r1j brow pads and eye
paint and comes out serrated (teeth 0.1-0.3 mm, visible at 55 and 120 px/mm). Per the brief: stop and report, no
re-meshing done.

### Triangle size (k0_measure.py, k6_numbers.py)
| region | median edge | p90 | max |
|---|---|---|---|
| groom brow + eye region (all faces) | 0.040 mm | 0.11-0.12 | 0.79 |
| bride eye region | 0.064 (white 0.040, lash 0.058, skin 0.091) | 0.235 | 0.85 |
| bride brow region | 0.103 (pad paint 0.074-0.082) | 0.28 (pad 0.18-0.21) | 0.82 |
| faces the NEW lines run through (longest edge per face) | groom 0.100 / bride 0.121 | 0.243 / 0.240 | 0.42 / 0.50 |
The medians look fine, but the pad/lash interiors are long slivers and fans left by the earlier conforming cuts: the
new lines cross them, so the face-edge boundary zig-zags. Brow new edge vs the design line (vertices on it): p95
0.056-0.075 mm, max 0.076-0.145 mm; eyes worse (iris side / lash top teeth up to ~0.3 mm in the 120 px/mm crops).
An ICM regulariser (k4_regular.py, area mismatch + LAM x boundary length, LAM 0.02 and 0.08) removed only the worst
single slivers (106 + 74 faces flipped); the teeth stay (renders/k_zoom_final_lam08.jpg: r1j | LAM 0.02 | LAM 0.08).

### What the labels-only try did (work/<who>_k_try.npz = same v, f, cap; l = LAM 0.02) - shape numbers
| brow | length | area mm2 before -> after | mean w (area/len) | max w (projected) |
|---|---|---|---|---|
| groom R | 6.10 -> 6.10 | 7.74 -> 4.67 (60 %) | 1.27 -> 0.77 | 1.38 -> 0.87 |
| groom L | 5.41 -> 5.41 | 6.84 -> 4.01 (59 %) | 1.26 -> 0.74 | 1.29 -> 0.88 |
| bride R | 5.02 -> 5.02 | 6.15 -> 3.09 (50 %) | 1.22 -> 0.62 | 1.32 -> 0.81 |
| bride L | 4.57 -> 4.57 | 5.48 -> 2.66 (49 %) | 1.20 -> 0.58 | 1.14 -> 0.72 |
(3D area includes the pad walls, so the bride's centred band loses more 3D area than its projected width: projected
band = 0.72 -> 0.56 x the pad's vertical extent, head fuller, tail thinner, min 0.42 mm.)  L/R area ratio: groom
0.86 (r1j 0.88), bride 0.86 (r1j 0.89): the pads' own difference.
Groom band anchored on the pad foot (ALPHA 0): a centred band leaves a 0.1-0.2 mm skin sliver between brow and frame.
Groom L still shows a thin skin streak + black slivers where its pad foot meets the frame top (k_zoom rows 2, 4).
Eye white (eye boxes): groom 4.59 -> 2.35 mm2 (lids lowered 0.30 mm at the centre, lower lid +0.04, corners trimmed
0.12), bride 4.26 -> 3.00 mm2 (lid -0.16, lower lid +0.06, corners 0.10); lash = band 0.38-0.44 mm, square ends, no
wing; iris = the r1j iris faces (its old cut kept) clipped by the new lids, same gaze; no catchlight.
Changed faces: groom 7,611 (12.11 mm2), bride 6,838 (11.84 mm2); outside the brow + eye may-sets 0 / 0; glasses frame
0 / 0; gold / green / red faces (nath, bindi, jewellery, clothes) 0 / 0; hair 0 (only brow-pad and eye-paint faces were
allowed to change).

### Opinion
Shapes: closer to the art (bride: thin arched brows, almond eyes, thin lash, no wing; groom: thinner brows on the
frame, calmer lids). Edges: worse than r1j - the brows read hairy/serrated and the eyes ragged; the owner would see
it. Do NOT patch the READY files with this.

### Options for the coordinator (need the owner's word: they break "labels only")
1. Re-cut the same designs with a conforming cut (face_trace cut_split / relief.paint_h as r1g/r1j did) on the brow
   pads + eye paint only, then re-export + one check_ready (the READY files change geometry: re-slice needed).
2. Keep r1j geometry and only do the parts that reuse OLD cut lines (e.g. remove the bride's wing = old lash faces past
   the white corner, keep the iris): small gain, still not the thin brows.
The design code (k1_brows.py, k2_eyes.py: parameters per person at the top) is ready to feed a conforming cut.

### Files (color_r1k/)
Tools: k_common.py, k0_measure.py, k1_brows.py, k2_eyes.py, k3_renders.py, k4_regular.py, k5_zoom.py, k6_numbers.py.
work/: <who>_k_try.npz (labels-only try, NOT shippable), <who>_final.npy / _lam08.npy (labels), brows_<who>.json,
eyes_<who>.json, numbers_final.json, k0_measure.json, design pictures brow_design_*.png.
renders/: k_faces_vs_art.jpg (art | r1j | r1k, 55 px/mm), k_faces_yaw.jpg (yaw 0 / -30 / +30: grey | r1k),
k_zoom_final_lam08.jpg (120 px/mm per brow / eye: grey | r1j | LAM 0.02 | LAM 0.08), k_faces_*_eyes.jpg (first try).
Studio hero NOT rendered (result not shippable).

### PROVEN rows
| row | done? | evidence / reason |
|---|---|---|
| T0 grey clay first | done | k0_<who>_front.png, k_zoom grey column, k_faces_yaw grey |
| C3 eyes semi-real | design done, edges NOT clean | iris clipped by lids, no catchlight, same gaze, lash 0.38-0.44 band, square ends; teeth from labels-only |
| C5 brows smooth edges | NOT met | new top edges serrated (labels only); min-cut + csmooth need re-triangulation |
| C9 protect masks | done | frame / gold / red / hair changes = 0 faces (numbers_final.json) |
| T10 never undo accepted | done | 0 faces changed outside the brow + eye sets |
| labels-only constraint | kept | same v, f, cap; STOP reported instead of re-meshing |

---------------------------------------------------------------------------------------------------------------------
# ROUND r1k2 (coordinator: option 1 = re-cut the r1k designs with a conforming cut; geometry may change only in the
# brow + eye boxes)
Note: the clock times written above in the labels-only part were my estimates; the real run was 21:33-21:42.

Checkpoint (21:54, ~12 min into r1k2): k7_cut.py cuts the r1k designs with pipeline/conforming_cut.split (weld-safe):
groom 1,436,658 -> 1,440,516 faces, bride 1,230,404 -> 1,234,956; 0 open / 0 non-manifold edges, bodies 6 -> 6 /
1 -> 1, old vertices bit-exact, 0 faces changed outside the boxes, 0 on frame / gold / green / red. Edges now lie
on the designed curves (renders/k2_zoom.jpg). Groom eye white 4.59 -> ~3.3 mm2. Fixed on the way: blunt white ends
(lids now meet: corner lift), tall square lash ends (tapered), a 2nd cut pass (re-cut tmin-clipped crossings into
slivers: dropped). Next: checks (hair_edge_score, view_sawtooth, autocheck), hero, report.

## r1k2 RESULT (22:03): designs cut into the mesh; edges clean at 120 / 312 px/mm. Renders only (no export, no slice).
Deliverables: work/groom_k.npz, work/bride_k.npz (keys v f l cap; old vertices bit-exact, cut vertices appended),
work/<who>_k_parent.npy (new face -> READY-final face), work/<who>_k_kind.npy (0 untouched, 1/2 brow R/L pad,
3/4 eye R/L zone), work/cut_<who>.json. Renders: renders/k2_faces_vs_art.jpg (art | r1j | r1k2, 55 px/mm),
renders/k2_faces_yaw.jpg (yaw 0 / -30 / +30: grey | r1k2), renders/k2_zoom.jpg (120 px/mm per brow / eye:
grey | r1j | r1k2), renders/k2_hero_studio_apricot_gold.png (hero_r1f/studio_gold.py, couple via
hero_r1f/prep_studio.py into color_r1k/studio/, palette color_r1j/studio/pal_apricot_gold.json).
Re-run: `python k7_cut.py` (both people, ~15 s) -> k9_checks.py -> k8_renders.py -> k10_checks.sh.

### Method (k7_cut.py; reuses pipeline/conforming_cut.split = the weld-safe split r1g/r1j used)
- Designs = the r1k ones, now as analytic curves; each curve is one conforming cut of a per-vertex field (brow plane
  s/t, or face-frame a/b), so every new colour edge lies ON its designed curve (no staircase).  Only vertices of
  brow-pad faces / eye-zone faces carry the field (frame / gold / green / red face vertices frozen), so only those faces
  and the ones sharing a cut edge split.  Labels = design evaluated at each new face centroid (exact after the cut).
- Min-cut on creases is not used for the NEW lines: inside the plateau / on the eyeball there is no crease to follow;
  the new lines are designed curves already smoothed (brow envelopes Gaussian sigma 0.30 mm along s; eye lids = cubic /
  quartic fits of the r1j opening, iris = circle).  The rest of each brow outline is r1j's min-cut + csmooth line,
  untouched.
- Brows: groom = pad below t_hi (top lowered; brow meets the frame at the pad foot, no skin streak), bride = band
  centred on the plateau; width f = 0.72 (head) -> 0.58 / 0.56 (tail) x pad width, >= 0.42 mm, <= pad - 0.12 mm.
- Eyes (C3 semi-real): groom lids lowered 0.13 mm at the centre, lower lid kept (corners pinched), iris r 0.70 (mean
  of the two r1j irises 0.67 / 0.73), CENTRED in both eyes (art looks at the camera; r1j had the L iris 0.07 mm toward
  the nose), bottom on the lower lid, clipped only by the upper lid; lash 0.40 mm.  Bride = r1k shape: lid -0.16,
  lower lid +0.06, iris r 0.78 (same gaze as r1j: both shifted +a 0.05-0.07), lash 0.38 -> 0.42 mm, no wing.
  Lash ends square but tapered (inner end to ~0.20 mm over 0.45 mm, outer to ~0.29 mm over 0.30 mm) - the plain
  square ends read as tall blocks.  Corner lift on the lower lid (decay 0.12 mm) so the lids meet: pointed white
  corners, no blunt white ends.
- Two clean-ups (model-specific, in k7): lash-band faces HIDDEN from the front under the serrated lid fold -> skin
  (groom 87, bride 355 faces; they made a detached black sliver + skin crack at the bride's R outer corner at yaw -30:
  work/spot_bR_out.png before, work/spot_both.png after); then zone islands < 0.04 mm2 -> their longest-border label
  (groom 15 pieces, max 0.023 mm2; bride 10, incl. one 0.048 mm2 black flick in the bride's L outer lid fold that
  hair_edge_score flagged as a sliver and that showed as a tiny wing at yaw +30: work/spot_bLo.png before,
  work/spot_bLo_y2.png after; limit raised 0.04 -> 0.06 mm2 for it).

### Numbers (check/checks_k.json, work/cut_<who>.json)
| item | groom | bride |
|---|---|---|
| faces / verts | 1,436,658 -> 1,440,536 / 718,279 -> 720,218 | 1,230,404 -> 1,234,956 / 615,104 -> 617,380 |
| old vertices moved | 0 (bit-exact) | 0 (bit-exact) |
| open / non-manifold edges | 0 / 0 (before 0 / 0) | 0 / 0 (before 0 / 0) |
| bodies | 6 -> 6 | 1 -> 1 |
| faces changed (split or relabelled) | 10,791 | 12,936 |
| changed outside the brow + eye boxes | 0 | 0 |
| changed on glasses frame / gold / green / red faces | 0 | 0 |
| cap array carried | yes | yes |
| eye white R / L mm2 (r1j -> r1k2) | 2.362 -> 1.682 / 2.232 -> 1.586 (total 4.59 -> 3.27) | 2.045 -> 1.334 / 2.215 -> 1.445 (total 4.26 -> 2.78) |
| brow R black mm2 (pad, 3D) | 7.74 -> 4.69 (61 %) | 6.15 -> 2.95 (48 %) |
| brow L black mm2 (pad, 3D) | 6.84 -> 4.23 (62 %) | 5.48 -> 2.56 (47 %) |
| brow width, projected mean (pad -> band) | R 1.01 -> 0.66, L 0.96 -> 0.63 (66 %) | R 0.80 -> 0.54, L 0.80 -> 0.53 (66-67 %) |
| brow length | unchanged (R 6.10, L 5.41) | unchanged (R 5.02, L 4.57; tail tip ~0.1 mm shorter) |
| L / R brow area | 0.90 (r1j 0.88) | 0.87 (r1j 0.89) |
(bride 3D area drops more than the projected width: the centred band leaves the pad walls.)
Residual: faces still straddling the iris circle by > 5 um (tmin-clipped crossings): 20-26 per eye, max 0.017-0.037
mm, total 0.03-0.06 mm2 per eye: sub-nozzle, invisible at 120 px/mm, faint ticks at 500 px/mm.

### What failed or was dropped in r1k2 (numbers)
- A 2nd cut pass (to catch crossings clipped by tmin 0.03): it re-cut the clipped points into 0.003-0.01 mm slivers;
  dropped (single pass + crossings within 1e-6 mm of an existing line are not re-cut).
- Corner-lift decay 0.22 mm made both bride eyes round (lost the almond); 0.12 mm kept the almond and still closes
  the corners.
- Groom iris at the fitted r1j centres: the L iris sat 0.07 mm toward the nose (cross-eyed look at 55 px/mm);
  centred in the eye opening instead (C3 same gaze).  Bride kept the fitted centres: both shift the same way
  (+0.05 / +0.07 mm in a), one consistent gaze as in r1j.
- Lash-band faces in the HIDDEN lid fold: first "hidden -> black" (filled the crack but made a black flag, 623 / 932
  faces), then "hidden by +0.04 mm depth -> skin" (cut real lash faces: 532 / 440, lash broke at the bride R corner),
  final = not seen by the front camera AND > 0.06 mm behind the front surface -> skin (87 / 355 faces).
- Residual, NOT fixed (sub-nozzle): iris-circle straddlers 20-26 faces per eye, max 0.017-0.037 mm off the circle,
  0.03-0.06 mm2 per eye; faint ticks only at 312-500 px/mm.  Lash ends are square cuts (tapered height) - at 120 px/mm
  the bride L outer end shows 2-3 ticks of ~0.02 mm.

### Opinion (honest)
- Edges: clean now.  Every new colour edge lies on a designed curve; at 120 px/mm the brows and eyes have no
  staircase / serration (renders/k2_zoom.jpg), unlike the labels-only try.  Only sub-0.04 mm ticks at 300+ px/mm.
- Shape vs art: closer than r1j on all four points the owner raised.  Groom brows 61-62 % of r1j area (66 % width),
  straight, L brow meets the frame without the streak; groom eyes calmer (white 3.27 mm2, in the 3.2-3.5 target),
  round centred iris on the lower lid, clipped by the upper lid only.  Bride brows thin arch with a fuller head and a
  tapered tail (66-67 % width); bride eyes almond, thin lash, no wing, white 4.26 -> 2.78 mm2.
- Watch: the bride white (2.78 mm2) is below the groom's; if the owner finds her eyes too narrow, BRIDE DROP 0.16 ->
  0.12 gives ~3.1 mm2 (one k7 run, 15 s).  Lash ends are square (tapered), not pointed.
- Not done (rules): no export, no READY patch, no slice.  READY geometry changed (cut triangles), so the next step
  after the owner's OK is re-export + verify_3mf + ONE check_ready slice of the READY files (not a paint-only patch).

### Checks on the final meshes (check/checks_k.log 22:10, check/checks_k.json, check/ac_compare.json)
| check | groom r1j -> r1k2 | bride r1j -> r1k2 |
|---|---|---|
| open / non-manifold / bodies | 0 / 0 / 6 -> 0 / 0 / 6 | 0 / 0 / 1 -> 0 / 0 / 1 |
| hair_edge_score semi_real (groom via c12_hair.py) | OK 0 flagged -> OK 0 flagged (glasses_frame 4 notches, not counted, as r1j) | OK -> OK 0 flagged (brows wig 0.113, eye_lash 0 slivers after the 0.048 mm2 flick fix) |
| view_sawtooth face, 7 views | PASS 0 -> PASS 0 | FAIL 7 / 0.083 mm2 -> FAIL 6 / 0.0705 mm2: 5 on the bindi (red, protected, untouched) + 1 earring (gold, protected); the r1j lash-tip spot is gone |
| autocheck (color_r1/leaks.py, report only, never --fix) | 406 findings / 10 >= 0.5 mm2 -> 407 / 13 | 393 / 4 -> 404 / 7 |
New >= 0.5 mm2 findings, all on the NEW DESIGN, none a leak (looked at each):
- groom: 4 x "island white -> black" 0.50-0.57 mm2 at a -3.1 / +3.1 / +5.0, b -0.4, view a+40: the eye-white halves
  beside the iris; smaller now (white 3.27 mm2 total) so each half falls under the island size (r1j already had one,
  0.56 at a -5.0).
- bride: "island white -> black" 0.55 at a -5.2 b -0.5 (R eye outer white half, same reason) and 2 x "strand black ->
  skin" 0.59 / 0.66 mm2, 2.0 mm long at a -5.4 b +2.2, view a+90 = the R brow TAIL seen side-on.  Real point for
  printing: the tail is thinner than the nozzle near its tip (band = pad - 0.12 mm where the pad is < 0.54 mm wide;
  autocheck mean 0.33 mm over 2 mm).  The tip may print slightly short.  If wanted: at bins with pad < 0.54 mm use the
  full r1j pad width there (the tail keeps the r1j tip; one k7 run).
- To declare at export (declared.json): the eye-white halves (both people) and the bride R brow tail, with this reason.

### Files (color_r1k/, all r1k2)
k7_cut.py (cut + labels; ENV: G_DROP, G_CT, ISLAND), k8_renders.py, k9_checks.py, k10_checks.sh, k11_straddle.py,
k12_ac_compare.py, work/spot.py (500 px/mm spot zoom), work/groom_k.npz, work/bride_k.npz, work/<who>_k_parent.npy,
work/<who>_k_kind.npy, work/cut_<who>.json, work/<who>_k_wf.npz (view_sawtooth input), studio/couple.npz +
labels.npy (2,675,492 faces), renders/k2_*.jpg / .png, check/*.

### PROVEN rows (r1k2)
| row | done? | evidence / reason |
|---|---|---|
| T0 grey clay first | done | k2_zoom grey column (r1k2 mesh), k2_faces_yaw grey |
| C3 eyes semi-real | done | iris clipped by the upper lid only, no catchlight, same gaze (groom centred), lash 0.38-0.42 mm, lids meet at pointed corners; groom white 3.27 mm2 (target 3.2-3.5) |
| C5 smooth edges (min-cut + csmooth, hair_edge_score, face_trace --polish-only if flagged) | done | new lines are designed smoothed curves cut conforming (no staircase); old outline = r1j min-cut line; hair_edge OK both; face_trace not needed (nothing flagged) |
| C9 protect masks / specks | done | 0 faces changed on frame / gold / green / red; zone islands < 0.06 mm2 merged (15 + 10) |
| T10 never undo accepted | done | 0 faces changed outside the brow + eye boxes; old vertices bit-exact |
| geometry only in the boxes, watertight | done | 0 open / 0 non-manifold, bodies 6 / 1 unchanged |
| renders before reporting | done | I looked at k2_faces_vs_art, k2_faces_yaw, k2_zoom (all 8 rows), spot zooms, hero |
| export / slice | NOT done (rule) | READY geometry changed -> re-export + verify_3mf + one check_ready after the owner's OK |

---------------------------------------------------------------------------------------------------------------------
# ROUND r1k3 (owner circled 4 spots on the BRIDE, r1j front-lit view; coordinator brief 22:20)
Checkpoint (~22:27, 7 min in; my clock note said 22:38 by mistake): diagnosis on the r1k2 bride with relief maps (k14_relief.py: front height map minus a 0.45 mm
gaussian base, crease map, paint outlines on top; work/k14_relief.jpg) and spot sheets (k13_spots.py; grey | flat |
lit at yaw 0 and the owner's yaw +35; work/k13_before.jpg).  Found:
1. R brow head: the sculpted pad's foot ring runs ~0.15-0.2 mm past the painted head (the r1k2 band is centred with a
   0.06+ mm skin margin, and at the head that margin shows on the steep head wall from the owner's side view).
   The bindi is ~1.5 mm from the brow head (not touching).
2. R eye inner corner: the sculpted upper lid wraps down round the inner corner (crease map); the lash stops with a
   square end ~0.1 mm before the corner, the sculpted lid round the corner is skin.
3. L brow tail: the sculpted brow ridge (between its two foot creases) continues ~1-1.5 mm past the painted tail,
   curving down toward the temple; r1j's pad (= my band's limit) stopped at the same place.  R tail: same check open.
4. Nath: gold covers the beads; one gold fleck on the skin under the top-left bead (seen at yaw +35); exact foot line
   vs gold to be measured on a relief-above-base field.
Plan: brow head = full sculpted pad (band -> pad over ~0.8 mm); tails extended along the traced ridge, >= 0.45 mm;
inner corner = lash continued along the sculpted lid to the corner tip; nath = gold exactly where the sculpt stands
> t0 above the skin base (conforming cut on the relief iso-line).  Groom tails: check only.

## r1k3 RESULT (22:41, ~21 min): 4 circles cut on the sculpt (bride only).  Renders only, no export / slice.
Deliverable: work/bride_k3.npz (v f l cap; r1k2 vertices bit-exact, new cut vertices appended), work/bride_k3_parent.npy
(face -> r1k2 face), _kind.npy, _box.npy (1 head, 2 corner, 3 L tail, 4 nath, 5 R tail).  No groom_k3: both groom
tails end at the glasses frame / temple with no sculpted crest past the paint (renders/k3_groom_tails_check.jpg).
Script: k15_fix.py (all fixes, ~30 s; `notails` = without the tail extensions), k16_checks.py, k17_renders.py.
Renders: renders/k3_bride_owner_view.jpg (owner's side camera yaw +35, lit: r1k2 | r1k3 | grey clay, circles 1-4 + 3b
marked), renders/k3_zoom.jpg (120 px/mm, yaw 0 and +35: grey | r1k2 | r1k3 | r1k3 lit, per circle + R tail),
renders/k3_faces_vs_art.jpg (art | r1k2 | r1k3), renders/k3_hero_studio_apricot_gold.png (couple = groom_k + bride_k3).
Method: front height map in the face frame (hmap.Proj from couple_gown_sherwani/color_r6), the target region drawn on
the map, its SDF sampled at each vertex -> pipeline/conforming_cut.split (weld-safe), labels by face; faces the map
does not see are labelled by centroid when within 1 mm behind the visible surface (the far side of a sharp crest).

| circle | what was wrong (traced on the clay) | fix | numbers |
|---|---|---|---|
| 1 R brow head + bindi | the r1k2 band is centred in the pad: a 0.15-0.3 mm skin rim between the band and the pad's foot at the head, seen on the steep head wall from the owner's side | head = the FULL sculpted pad, ramping back to the r1k2 band 0.35 -> 0.95 mm from the head | +0.305 mm2 black; bindi 1.4 mm away, untouched (red faces changed 0) |
| 2 R eye inner corner | the sculpted upper lid wraps ~0.63 mm down round the inner corner past the lash's square end; it was skin | lash continued along the lid ridge (smooth fitted path, width 0.26 -> 0.14 mm) to its end | +0.171 mm2 black |
| 3 L brow tail | the sculpted brow crest runs ~1.2 mm past the painted tail, curving down to the temple (r1j and r1k2 both stopped short) | tube >= 0.46 mm along the crest (smooth fitted path from inside the band tail), reach capped at 1.25 mm past the tail | +3.40 mm2 black (3D; ~0.9 mm2 seen from the front, the rest is the crest's far side) |
| 3b R brow tail (check) | same crest, same length | same fix, for symmetry | +2.84 mm2 black (3D) |
| 4 nath | gold matched the beads; a gold TICK on the skin left of the top bead (seen at yaw +35) and 2 tiny gold flecks | tick = gold that is thin in the front map (outside a 0.05 mm opening) AND at skin level (< 0.05 mm above the base) -> skin; flecks by the island clean-up | -0.019 mm2 gold (42 faces changed, 34 of them the tick) |

Checks (check/checks_k3.json, check/checks_k3.log): faces 1,234,956 -> 1,236,380, verts 617,380 -> 618,092; r1k2
vertices bit-exact; 0 open / 0 non-manifold (before 0 / 0); bodies 1 -> 1; cap carried.  Faces changed 3,730, of
which 32 lie just outside my box masks: SPLIT only (they share a cut edge), label unchanged, 0.23 mm2 total.
hair_edge_score semi_real: OK, 0 flagged (brows wig 0.186 maxLW 0.54, eye_lash wig 0.046).  view_sawtooth face:
FAIL 12 / 0.127 mm2 (r1k2: 6 / 0.0705 = bindi + earring, unchanged); the 6 new spots are the blunt TAIL TIPS
(L a +6.0..6.3, R a -6.95; 0.006-0.019 mm2 each, seen at yaw +-30..60): the crest is serrated (Tripo sawtooth) and the
tube's round end crosses the teeth.  Not fixed in the time box.

What failed (r1k3):
- Nath by relief iso-line (gold = sculpt > 0.05 mm above a biharmonic skin base, cut on the iso-line): the base sits
  too high on the cheek side of the chain, so it stripped gold off the real beads' right walls (0.36 mm2 "gold on
  skin" were mostly bead walls).  Reverted to the minimal tick fix.  work/k13_try1.jpg.
- Tails, try 1 (tube along the raw skeleton, vertex depth tol 0.10): knobs on the band and a skin crack along the
  crest; try 2 (fitted path, tol 0.35): still split into two strips (the crest's far-side faces unseen).  Fixed with
  tol 1.0 + unseen faces by centroid.  work/k13_tails_try2.jpg.
- Corner try 1 (tube along the raw skeleton): wobbly worm shape with a spur; fixed with a fitted path.

Opinion (honest): circles 1, 2 and 4 now follow the clay and the edges are clean at 120 px/mm (k3_zoom).  Circle 3:
the tail now follows the sculpted crest and is >= 0.46 mm (fixes the thin-tail print risk), but the tips are blunt
with small notches (view_sawtooth spots above), and from the FRONT both tails now hook down toward the temples (the
art's tails end with a gentler drop): k3_faces_vs_art.jpg.  In the hero (front, 3/4 of her face) the L tail reads as a
natural arch.  If the owner finds the hooks too long: EXT_MAX 1.25 -> 0.8 mm (one 30 s run) or `notails`.
The R brow head is now a full rounded head (the sculpted pad end), heavier than r1k2 in the front view.
Next after the owner's OK: re-export + verify_3mf + one check_ready slice (geometry changed).

### PROVEN rows (r1k3)
| row | done? | evidence / reason |
|---|---|---|
| T0 grey clay first | done | k13_before.jpg, k14_relief.jpg, k3_bride_owner_view grey, k3_zoom grey |
| trace the sculpt, then colour (owner's standing ask) | done | head pad, lid ridge, brow crest from the height map; nath tick by thinness + height |
| C5 smooth edges | done for 1, 2, 4; tails: smooth sides, notched tips | k3_zoom; view_sawtooth 6 new tip spots |
| C9 protect / specks | done | bindi, gold (except the tick), eye white untouched; islands < 0.06 mm2 merged |
| T10 never undo accepted | done | changes only in the 5 boxes (+32 split-only faces at their edges) |
| watertight | done | 0 open / 0 non-manifold, 1 body |
| export / slice | NOT done (rule) | after the owner's OK |

## r1l (both people; owner: "use our tools which we made to trace clay geometry there all un colored edges and uneven eyebrows and ires")
Checkpoint (23:22, 10 min in): start = r1j READY finals. New check `l1_clay.py` (uncoloured clay from the sculpt only: brow pad =
j2-style crease min-cut on the relief, eye opening = watershed of the crease map between the iris centre and the
raised lid arcs) + `l1_view.py`. r1j baseline: bride brows uncoloured 0.12 / 0.21 mm2 (pad already traced; the
remaining clay is the tail crests), eyes white on lid 0.62 / 0.62 mm2, lash gap at the corners 0.32-0.43 mm, iris
visible area L/R 0.89 (fails 5 %), both irises looking outward. Groom numbers need the glasses-occlusion mask (next).
Next: l2_fix.py (opening / shared-radius iris / lash band into the corners, bride tails + nath tick + corner).

### r1l outputs (renders only; no export / slice / git)
- `work/groom_l.npz`, `work/bride_l.npz` = full r1l (clay-traced eyes + brows + irises), with `_parent`, `_box`, `_masks`.
- `work/groom_li.npz`, `work/bride_li.npz` = VARIANT li: the r1j eye whites and lashes kept, only the irises evened (one
  radius, centred in the eye, same visible area); bride brows + nath tick as r1l. Made at the end because the full
  r1l eyes look less clean than r1j in the front render (see below).
- Renders: `renders/l_owner_view.jpg` (yaw +35: r1j | r1l | clay), `renders/l_faces_vs_art.jpg`,
  `renders/l_zoom_groom.jpg`, `renders/l_zoom_bride.jpg` (120 px/mm, clay | r1j | r1l, magenta = uncoloured clay, cyan =
  overpaint / white on the lid, green = the sculpt outline), `renders/l_bride_brow_ends.jpg` (brow ends y0 / y+35),
  `renders/li_faces_vs_art.jpg`, `renders/li_owner_view.jpg` (r1j | r1l | li), `renders/li_hero_studio_apricot_gold.png`
  (li, Blender studio gold). `renders/l_hero_studio_apricot_gold.png` is from an EARLIER r1l iteration (try 4), not the
  final r1l.
- Tools: `l1_clay.py` (the new uncoloured-clay check) + `l1_view.py`, `l2_fix.py` (L_MODE=clay -> _l, L_MODE=iris -> _li),
  `l3_renders.py`, `l4_checks.py who [l|li]`, `l5_checks*.sh` (hair_edge, view_sawtooth, autocheck), `l6_ac_compare*.py`,
  `l7_hero*.sh`, `l8_tail.py`, `l9_li.py`. Checks in `check/clay_<who>_<r1j|r1l|r1li>.json`, `check/checks_<l|li>_<who>.json`,
  `check/checks_l.log`, `check/checks_li.log`.

### Method (reused tools; model-specific code only for the eye opening)
1. Uncoloured-clay check (`l1_clay.py`, front height map of the face frame, 60 px/mm, glasses hidden, pixels behind the
   frame not counted). Brow pad = the j2 crease min-cut (row 80): thin-plate relief under the brow, core = relief > 0.45 x
   plateau, watershed of the crease map out to the foot ring (<= 0.45 mm). Eye opening = watershed of the crease map between
   the iris centre and the raised lid arcs (relief > 0.03 vs gaussian 0.5 mm), guarded to <= 0.25 mm from the r1j eye,
   lower lid no deeper than the shallower of the person's two eyes (groom L leaked onto the lower lid without it), grown
   along the eye axis past the corners through recessed clay (the watershed closed ~0.5 mm short of the groom R corner).
   Seeds (camera, core) come from the r1j labels through the face parent, so r1j and r1l are measured on the same masks.
2. Brows (bride; `l2_fix.brow_cut`): conforming cut along the pad itself (opening 0.06 mm, contour sigma 0.10 mm), black
   in, black off the pad in the zone (pad + 0.6 mm, no hair) -> skin. k15.fix_tail (r1k3) replaced: on the r1j whole pad
   it found no crest on R and a 0.137 mm stub on L. Groom brows NOT changed (see failures).
3. Eyes (both people): white = opening; white outside -> black on the upper lid margin (<= 0.25 mm), skin elsewhere; lash =
   ONE piece (r1j lash + upper-margin white + 0.12 mm band on the upper contour + 0.08 mm round both corners, closed,
   smoothed 0.05 mm); white left on unseen lid undersides -> black/skin by centroid. Irises: one radius per person (mean of
   the two r1j irises), centred across the opening, height set so both show the same visible area (search +-0.3 mm).
4. Kept from r1k3: nath tick (34 faces, 0.017 mm2 gold -> skin). Dropped: the R inner-corner ridge lash (k15.fix_corner)
   left a detached 0.1 mm2 blob past the corner once the lash band reaches the corner.

### Numbers, r1j -> r1l (-> li) (clay check, mm2 / mm, front)
| feature | r1j | r1l | li |
|---|---|---|---|
| bride brow R uncoloured / overpaint | 0.12 / 0.17 | 0.01 / 0.00 | same as r1l |
| bride brow L uncoloured / overpaint | 0.21 / 0.33 | 0.06 / 0.00 | same as r1l |
| bride brows L/R length, area, mean width (painted) | 0.94, 0.92, 0.98 | 1.00, 0.93, 0.93 | same |
| bride pads L/R (the sculpt) length, area, mean width | 1.02, 0.94, 0.92 | (same clay) | |
| bride eye R/L white on lid | 0.57 / 0.56 | 0.00 / 0.00 | 0.56 / 0.55 (r1j whites kept) |
| bride eye R/L skin in opening | 0.03 / 0.04 | 0.00 / 0.01 | 0.03 / 0.04 |
| bride eye R/L lid gap (upper contour without lash) | 1.70 / 1.65 mm | 0.00 / 0.00 | 1.70 / 1.60 |
| bride eye R/L corner gaps | 0.20, 0.37 / 0.39, 0.02 | 0.00, 0.00 / 0.02, 0.02 | as r1j |
| bride iris R/L visible area, L/R | 1.22 / 1.09, 0.89 (FAIL 5 %) | 1.26 / 1.25, 0.99 | 1.22 / 1.19, 0.98 |
| bride iris radius (shared) / gaze R, L (opening half-widths) | 0.788, 0.765 / -0.10, +0.16 | 0.777 / -0.01, +0.03 | 0.777 / -0.14, +0.13 |
| groom eye R/L white on lid | 0.52 / 0.21 | 0.00 / 0.00 | 0.51 / 0.20 |
| groom eye R/L skin in opening | 0.03 / 0.29 | 0.01 / 0.01 | 0.03 / 0.29 |
| groom eye R/L lid gap | 1.47 / 1.47 mm | 0.25 / 0.00 | 1.32 / 1.40 |
| groom iris R/L visible, L/R | 1.05 / 1.09, 1.04 | 1.17 / 1.23, 1.05 | 1.16 / 1.22, 1.05 |
| groom iris radius (shared) / gaze R, L | 0.669, 0.726 / -0.13, +0.13 | 0.698 / +0.04, +0.00 | 0.698 / -0.13, +0.14 |
| groom brows | uncoloured 1.23 / 0.78, overpaint 0.71 / 0.35 (NOT trusted, see failures) | unchanged | unchanged |
li gaze: centred in the r1j white (both eyes the same, mirrored), which sits ~0.13 half-widths outward of the sculpted opening.

### Geometry / change checks (l4_checks.py)
| check | groom r1l | bride r1l | groom li | bride li |
|---|---|---|---|---|
| faces | 1,436,658 -> 1,439,722 | 1,230,404 -> 1,234,588 | -> 1,438,008 | -> 1,233,256 |
| open / non-manifold after | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| bodies | 6 -> 6 | 1 -> 1 | 6 -> 6 | 1 -> 1 |
| old vertices bit-exact | yes | yes | yes | yes |
| glasses frame faces split / relabelled | 0 / 0 | - | 0 / 0 | - |
| faces changed outside the boxes | 0 | 10, split only, 0 relabelled (0.024 mm2) | 0 | 0 |
| label change in boxes mm2 | eye R 2.04, L 1.73 | eye R 1.61, L 2.04, brow R 0.84, L 1.58, nath 0.02 | eye R 0.28, L 0.23 | eye R 0.21, L 0.19, brows as r1l |
| whole-part white mm2 (bride has white only in the eyes) | - | 4.26 -> 1.96 | - | 4.26 -> 4.09 |

### What I saw in the renders (looked at every sheet)
- Bride brows (`l_zoom_bride.jpg`, `l_bride_brow_ends.jpg`, `l_owner_view.jpg`): R = the whole pad, clean outline on the
  crease, uncoloured 0.12 -> 0.01 mm2. L = the whole pad incl. the pointed head; BUT the L tail now follows Tripo's
  serrated crest: the upper edge of the last ~1 mm shows 3-4 teeth at 120 px/mm and is visible at yaw +35 (r1j had a
  smooth taper and left the serrated crest skin, 0.21 mm2 magenta). Following the sculpt exactly = following its teeth.
  Options for the owner: (a) keep (traced), (b) smooth that 1 mm of crest geometry (sculpt change, needs OK), (c) r1j
  tail (smooth, leaves ~0.1 mm2 of the crest uncoloured). R head has one small spike (0.1 mm).
- Eyes r1l: lash follows the sculpted lid into both corners, no white on the lid, no skin rim in the opening, irises the
  same size and centred. But in the flat front render (`l_faces_vs_art.jpg`) the eyes read SMALLER and a little ragged:
  the sculpted opening is smaller than r1j's painted white (bride white 4.26 -> 1.96 mm2 total), the lower contour
  follows the faceted lower lid (small steps), and a few white tips / skin notches remain at corners (groom R outer
  corner hook; bride L inner corner). At yaw +35 (`li_owner_view.jpg`) r1l reads fine but with the "heavier lash" look.
- Variant li (`li_faces_vs_art.jpg`, `li_owner_view.jpg`): r1j eyes with only the irises evened. Reads closest to r1j and
  the art (open eyes, big whites, clean contours), irises now equal (L/R 0.98 bride, 1.05 groom visible area, one
  radius) and centred in the white; it does NOT fix the white on the lid margins (0.55 mm2 per bride eye, measured).
- Groom brows: the clay check pad is wrong for him (`l_zoom_groom.jpg`: the pad runs into the glasses-frame gap under
  the brow and climbs the hair-fringe bumps), so its 1.23 / 0.78 mm2 "uncoloured" is a measuring artifact, not paint.
  Groom brows left as r1j (row 80 whole pads). Groom eye L in the sculpt is ~40 % bigger than R (opening 2.68 vs 1.92
  mm2); r1j painted them uneven too (white 1.13 vs 0.76). r1l follows the sculpt (white 1.35 vs 0.61) = the groom's
  eyes look MORE uneven in r1l; li keeps r1j's (1.02 vs 0.64).

### Failures and dead ends (r1l, with numbers)
- Clay-check brow pad v1 (relief > t0 component): took in the forehead slope above the pad; replaced by the j2 crease
  watershed. Hair locks joined the pad: fixed by keeping only the core piece nearest the r1j paint (+ pieces <= 0.4 mm).
- Eye opening: watershed from the iris leaked through the corners; crease-ring thresholds leaked onto the lower lid; ridge
  markers found 0.75 mm2 openings; long lid-arc markers broke the bride; groom L leaked onto the lower lid (2.9 vs 1.8
  mm2), only partly fixed by the guard and the shared lower-lid depth (2.68 mm2). Corner growth first drew white spikes
  down the lower-lid crease (fixed: +-0.13 mm of the eye axis + opening).
- Eye fix v1 turned white past the corners into black wedges; a separate lash band left a skin sliver + black flecks;
  fixed by the one-piece closed + smoothed lash target.
- k15.fix_tail (r1k3) on the r1j pads: no crest found on R, 0.137 mm stub on L: replaced. k15.fix_corner: detached
  0.1 mm2 black blob past the corner: dropped. BROW_SIG 0.2 rounded off the bride L head (0.50 mm2 uncoloured): 0.10 +
  opening 0.06 -> 0.06 mm2.
- Iris area planned on the full opening but measured on the eroded one (groom L/R 1.06): planning on the eroded window
  -> 1.05 / 0.99.
- Groom brows: no fix made (check unreliable behind the glasses, see above). Not done, by decision.
- `renders/l_hero_studio_apricot_gold.png` was rendered from try 4 of r1l (before the last eye clean-up and the bride
  brow sigma change); not re-rendered for the final r1l (time box). li has its own hero.

### Shared checks (l5/l6; r1j numbers from color_r1k/check/*, same tools and cameras)
- hair_edge (`color_r1c/c12_hair.py`): groom r1l OK (brows wig 0.090, 0 notches). Bride r1l OK overall, brows wig 0.101
  -> 0.154 and 0 -> 1 notch (the L tail teeth), eye_lash wig 0.238 -> 0.145 (better).
- view_sawtooth (7 views, half 8 mm): groom r1l PASS (0 spots). Bride r1l FAIL 0.108 mm2 / 9 spots; r1j FAIL 0.0705 / 6
  (bindi 5->0 x5 + earring 0->3, unchanged). NEW in r1l: 1->0 at (19.81,-11.03,179.93) 0.011 + (20.45,-10.43,179.27) 0.020
  in the -30 view = the bride L brow tail teeth; 1->0 at (8.83,-8.48,179.41) 0.007 in the +60 view = the R brow outer end.
  (sawtooth positions are in the tool's own frame, ~3-5 mm off the part mesh, so "brow ends" is from the offsets to
  the bindi spot, not a mapped face.)
- autocheck (`color_r1/leaks.py`, -75 / -30), findings within 0.6 mm of the r1l boxes:
  groom r1j 39 / 6.13 mm2 (1 >= 0.5) -> r1l 50 / 6.81 (0 >= 0.5); new vs gone: 19 new 1.59 mm2, 18 gone 2.66 mm2; the
  new ones are white/black islands + strands at the eye corners seen at +40/+90 (eye R inner corner a=-2.86, 0.23 mm2).
  bride r1j 50 / 7.72 (0 >= 0.5) -> r1l 76 / 9.40 (1 >= 0.5); 26 new 3.76 mm2, 21 gone 2.86 mm2. The largest new ones:
  black island 0.574 + strands 0.34 / 0.27 at the L brow TAIL (box 21, a=5.4-5.6, b=2.3-2.7: the crest teeth), white
  islands 0.37 / 0.35 / 0.33 at the R eye (a=-4.9, b=-0.5, side views) and 0.27 at the L eye (a=2.8).
- li: hair_edge groom OK (brows 0.080), bride OK, brows 0.152 / 1 notch (same brows as r1l), eye_lash wig 0.086 (r1j
  0.238 per the r1k3 run; r1l 0.145). li sawtooth / autocheck: below; li hero `renders/li_hero_studio_apricot_gold.png` done
  (looked at it: full figure reads clean, faces small at that scale).

### Opinion
r1l does what was asked on the clay numbers (bride: uncoloured clay 0.33 -> 0.07 mm2 on the brows, white on the lid
1.13 -> 0.00, lid gaps 3.35 mm -> 0, irises one radius and equal within 1 %, centred), but two things make it NOT a
clear win for the owner: (1) the bride L brow tail now copies Tripo's serrated crest (sawtooth + autocheck both flag it);
(2) eyes painted to the sculpted opening read smaller and less clean than r1j in a flat front view. My recommendation
to show the owner: bride brows r1l (with the L tail choice a/b/c above) + eyes as li (r1j eyes, irises evened), or the
full r1l, side by side (`renders/li_faces_vs_art.jpg`, `renders/li_owner_view.jpg`). Groom: li (irises only) is the
safer change; r1l makes his eyes more uneven because his sculpted L eye is bigger.

### PROVEN-row table (r1l)
| row / item | done? | evidence | reason / note |
|---|---|---|---|
| Start from READY finals r1j (not r1k2/k3 thin bands) | done | l2_fix loads `color_r1j/ready/final/*.npz`; old vertices bit-exact | coordinator |
| Row 80 brows = whole sculpted pad on the clay crease (j2 crease min-cut) | done, bride | pad = j2-style watershed; brow uncoloured R 0.12 -> 0.01, L 0.21 -> 0.06 mm2, overpaint 0.17/0.33 -> 0.00 | groom not changed: check unreliable behind the frame |
| Brow head + tail to the sculpt's end (r1k3 keep) | done, bride | L head follows the pointed pad, L tail to the crest end | L tail copies the crest teeth (FAIL visually; sawtooth + autocheck) |
| Even L/R brows | measured | bride painted L/R length 1.00, area 0.93, width 0.93; the sculpt's pads 1.04 / 0.96 / 0.92 | L pad ~8 % narrower in the sculpt: followed it |
| Uncoloured-clay check (NEW tool) | done | `l1_clay.py` + `check/clay_*_{r1j,r1l,r1li}.json`, magenta/cyan in `l_zoom_*.jpg` | groom brow pads mis-measured (glasses gap, fringe) |
| Lash follows the sculpted lid into both corners | done (r1l) | lid gap bride 1.70/1.65 -> 0/0 mm, groom 1.47/1.47 -> 0.25/0; corner gaps <= 0.03 except groom R outer 0.25 | li keeps r1j lash (gaps as r1j) |
| Eye white = sculpted opening (no white on lid, no skin rim) | done (r1l) | white on lid bride 0.57/0.56 -> 0/0, groom 0.52/0.21 -> 0/0; skin in opening groom L 0.29 -> 0.005 | eyes read smaller in front; li = not done there |
| Irises: one radius, area within 5 %, same gaze (ssm r1f precedent) | done | bride r 0.7765, visible 1.26/1.25 (0.99); groom r 0.6975, 1.17/1.23 (1.05 = at the limit); gaze <= 0.04 | li: 0.98 / 1.05, centred in the r1j white |
| Nath tick removed (r1k3 keep) | done | 34 faces, 0.017 mm2 gold -> skin | |
| Inner-corner ridge lash (k15.fix_corner) | dropped | left a detached 0.1 mm2 black blob | the corner cap of the new lash covers it |
| Glasses frame untouched | done | frame faces split 0 / relabelled 0 (l4) | |
| Watertight, 0 open / non-manifold, bodies same | done | l4: 0/0, groom 6 -> 6, bride 1 -> 1, cap same | |
| Faces changed outside the boxes | done | groom 0; bride 10 split-only (0.024 mm2), 0 relabelled; li 0 / 0 | |
| hair_edge | done | OK both; bride brows 0 -> 1 notch (L tail) | regression = the tail |
| view_sawtooth | done | groom PASS; bride FAIL 0.108 (r1j 0.0705), +3 brow-end spots | bindi/earring spots pre-existing |
| autocheck vs r1j | done | in-box groom 39 -> 50, bride 50 -> 76 (L brow tail 0.574 island) | |
| Renders: owner view, faces vs art, 120 px/mm zooms with masks, hero | done | `renders/l_*`, `renders/li_*`; looked at all | r1l hero is from try 4 (not the final r1l) |
| Time box ~45 min | over by ~10 min | started 23:12, hand-back ~23:55 + li extras | li variant added at the end |
- li view_sawtooth: groom PASS; bride FAIL 0.120 / 10 spots = the r1l spots (same brows) + one more 1->0 0.012 mm2 at
  (20.57,-10.64,177.26) in the -30 view, ~2 mm below the L brow tail spots (probably the L eye outer lash end; NOT
  explained: li changes only the iris inside the r1j white).
- li autocheck (in boxes): groom 39 / 6.13 mm2 -> 43 / 6.78 (>= 0.5: 1 -> 1, all big ones also in r1j: eye-white
  islands split by the iris at side views); bride 50 / 7.72 -> 56 / 9.78 (>= 0.5: 0 -> 3): the L brow tail island 0.574
  (new, the r1l brows), eye L white island 0.531 (also in r1j, front view) and 0.519 (same place, +90 view, new).

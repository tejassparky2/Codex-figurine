# krishna_flute_seated round 1: colour (renders only), owner 2026-12-14 "meanwhile start Krishna model colouring"

Job: seated Krishna with flute, semi_real face, 130 mm, ONE piece (Tripo made it one body; never split without the owner).
Art: approved/krishna_notilak.png (tilak removed before Tripo). Clay: intake/front-clay.png. Intake: intake/measure.json
(1 body, watertight, 1,998,440 faces, 107.7 x 87.3 x 130 mm; head frame in heads.person1; interocular 13.6 mm, eye
openings L 2.27 / R 1.80 mm; base contact 25 % -> plane-cut 1.3 mm for 80 % (allowed, under 1.5 mm)).
GLB: models/krishna_textured.glb (never re-download, never re-generate; no paid calls).

READ FIRST, apply every row without being asked: docs/PROVEN_METHODS.md, docs/SCRIPT_REGISTRY.md, docs/RULES.md (4.10
semi-real eyes), docs/SCULPT_TRACE_METHOD.md, docs/F1.md (mesh density), docs/GEMINI_METHOD.md (shape locks).
Lesson from the couple (owner 2026-12-14, docs/claude_memory/no-open-rows-before-sending.md): the paint must follow the
CLAY everywhere (no uncoloured sculpt edges, no colour on flat clay next to a raised part), whole body, all sides.

## Palette (JOB.yaml) and object -> colour
0 skin Apricot #E6BAA8 | 1 black #0E0E10 | 2 white #F4F4F4 | 3 gold Silk Gold #D4AF37 (render metallic) |
4 yellow #F9D71C-ish shelf Yellow (use pipeline/rules.py SHELF hex) | 5 green Grass Green #00B51B (SHELF hex).
- skin: face, arms, chest, hands, feet.
- black: hair (curly locks, solid masses), beard + moustache (by CLAY shape: solid, smooth outline, no stubble dots),
  brows (whole sculpted pad).
- white: eye whites (semi-real, RULES 4.10: big black iris 0.8 x opening clipped by lids, NO catchlight, thin lash,
  same gaze = head direction; narrow opening < 1.8 mm -> 0.58 x + 0.4 mm lash). Examples the owner approved:
  ../../../codex 3d model color/examples/semi_realistic_eyes/ (C:\Users\tejas\Documents\codex 3d model color\...).
- gold: crown (whole crown object), flute, ALL jewellery by SHAPE (necklace beads, bangles, armlets, anklet,
  earrings, finger rings), tilak painted FLAT on the forehead (U shape, size/place from input/krishna_art.jpg: RULES 3.6).
- yellow: dhoti incl. its sculpted pattern borders (the art borders are the same yellow: no edge needed there).
- green: stole (with its sculpted border, same green), peacock feather, the green bead strands of the necklaces
  (art: some strands green, some gold: follow the art strand by strand).
- Feather eye: the art centre is teal/blue with a gold ring. No blue in the palette. Render TWO variants for the
  owner: A = gold ring + black centre (6 colours), B = gold ring + Light blue / Royal blue centre (7th colour:
  report the extra stops it costs). Default for everything else = A.

## Precedent table (T1: every feature in the FIRST pass)
| feature | precedent | script |
|---|---|---|
| object split (crown, flute, stole, feather, dhoti) | C13 SAM 2.1 multi-view lift | projects/family_70th_birthday/color/sam_lift.py + apply_sam.py (venv .venvs/partfield) |
| bead strands, bangles, armlets, anklet | C6 bead relief / sphere fit | couple_green_saree/color_r1m/m2_mala.py, m20/m21; seated_sweatshirt_mala/color_r1/s2_mala.py |
| hair edge at skin, crown edge on hair | C5 crease cut + csmooth | couple_green_saree/color_r1m/m8_hairline.py (watch: lock-tip chips), color_r1j j1-j3 |
| brows | whole sculpted pad (owner 2026-12-12) | couple_green_saree/color_r1j/j1_maps.py..j3_cut.py, color_r1m/m3_bride.py |
| beard / moustache | C11 clay shape in a 2D front view + SDF + conforming cut | seated_sweatshirt_mala/color_r1g/i9_mirror2d.py |
| eyes semi-real | C3 / RULES 4.10, sub-triangle | seated_sweatshirt_mala/color_r1b/b1_fix.py (decal_refine 2 levels) |
| borders, stole edges | C7 designed smooth line where no crease | couple_green_saree/color_r1m/m4_borders.py |
| cuts | C10 conforming cut, weld_safe | pipeline/conforming_cut.py |
| check | B1b whole-body clay check | scripts/clay_check.py --relief-labels 3 (flat gold > 15 mm2 = designed, e.g. tilak/flute OK) |

## Before colouring (P1, P3, T0)
1. T0: grey-clay sheet of the face (yaw 0/+-35) next to the art: mark each feature SCULPTED / SMOOTH.
2. P3 / F1: mesh density for 130 mm (~0.95 M faces at 150 mm equivalent edge length); reduce locally if needed.
3. P1 pause plan FIRST: 6 colours on 4 heads. Count the colours present at every height (0.3 mm margin) at tilt -45
   (face up) and upright, with scripts/pause_plan.py (assign_heads_min_pauses + count_stops), plus a turn x tilt scan
   (projects/couple_gown_sherwani/tools/orient_scan.py). Tilt only with 0-2 stops, else upright (+ set_support.py, F1b).
   If no plan exists: list the colliding colours per height and the options (merge, angle) and STOP for the owner;
   do not merge a colour without the owner's OK.

## Deliverables (renders only: NO export, NO gate --slice, NO READY file, NO paid call, NO git)
Work only in projects/krishna_flute_seated/color_r1/. Python C:\Users\tejas\.venvs\e3d\Scripts\python.exe; heavy steps
`python scripts/f1/waitfor.py --ram 3` first (another worker runs the couple). Time box 75 min; checkpoint npz + a
REPORT line at 30 min.
- work/krishna_r1.npz (v, f, l per face) + work/pause_plan.json (tilt, heads, stops, pause Z, colours per height).
- renders: r1_hero_front.png (studio, filament colours, silk gold metallic: couple_green_saree/hero_r1f/studio_gold.py),
  r1_turnaround.jpg (front/right/back/left, one locked lens), r1_face_vs_art.jpg (face yaw 0/+-35 next to the art and
  grey clay), r1_feather_variants.jpg (A vs B), r1_jewellery.jpg (necklaces, bangles, armlets, anklet, rings close).
- checks: clay_check (all views) totals + sheets, autocheck/colour_cleanup per PROVEN, hair_edge_score, view_sawtooth on
  the face, 0 open / 0 non-manifold. LOOK at every sheet yourself.
- REPORT.md: precedent table with done / not done + numbers; pause plan; open faults (none hidden); fragile parts to
  watch (feather, flute ends, earrings, crown spikes) with their smallest sections in mm2.

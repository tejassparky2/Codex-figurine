# couple_green_saree, colour round r1: brief for the worker (Opus, extra-high effort)

Written by the coordinator, 2026-12-07 night. Owner's words for this round: "Ok go with model 2 use all we done learnt
researched used other agents use all things and knowledge accurately".
The owner works over Remote Control and judges from renders: faces first (smiles, lips, eyes), then leaks/edges.

## Goal
A first coloured, gated candidate of the Maharashtrian couple (semi-realistic, **200 mm**), matching
`approved/couple_green_saree_v2.png`, with zero leaks, every edge on the sculpt (or a designed line where the sculpt
has no crease), zero hand-painting, split into **him | her** (owner-approved split) and exported as two U1 paint_color
3MFs that pass the gate. NOT the READY print files: those come after the owner OKs the renders.

## Read first (in this order)
**Apply every row of `docs/PROVEN_METHODS.md` by default** and end the report with its row table (owner 2026-12-08).
0. **`color_r1/LESSONS.md`** (what worked / failed on every earlier job, per feature, with sources; ends with a
   ranked Top 15 for this job). Its note that hair_edge_score / face_trace_gemini are "not committed" is out of date:
   both are on master (merge 20c91c6).
1. `CLAUDE.md` (project rules), the last ~80 lines of `SESSION_LOG.md`, `docs/OWNER_REQUESTS.md` (last 30 lines).
2. `docs/SCULPT_TRACE_METHOD.md`: the method. Trace every feature to the sculpt, cut along it (watertight conforming
   split), render every change next to the grey sculpt before keeping it.
3. `docs/RULES.md` sections 4 (colour, 4.3 mouth, 4.5 glasses, 4.6 edges, 4.7 geometry beats texture, 4.8b/4.8c
   check objects + sides, **4.10 semi-realistic eyes**), 5 (5.7 soles, 5.12-5.16 print, **5.14 glue joints**), 8.
4. `docs/COLORING_PLAYBOOK.md` (table), `docs/F1.md` (results + recommendation), `docs/GEMINI_METHOD.md` (geometric
   locks for small raised parts: height above a fitted surface, never texture colour), `docs/FRAGILE_PARTS.md`.
5. Reports of what worked: `projects/family_70th_birthday/color_r14/REPORT.md`, `REPORT_r15.md`; the couple rounds
   `projects/couple_gown_sherwani/color_r6/`, `color_r7/` (s7.py, csmooth.py: Gaussian smoothing of a boundary chain
   along arc length, then cut), `color_r8/` (s8.py) and their SESSION_LOG entries (2026-12-05).
6. This job: `projects/couple_green_saree/README.md` (everything so far: art edits, nath plan, palette, scans, split,
   face metrics), `JOB.yaml`, `intake/measure.json` + `measure_*.png`.

## Inputs
- Mesh: `projects/couple_green_saree/models/couple_green_saree_9777c17f_retry1_textured.glb` (model 2 = Tripo free
  retry, 1,912,676 faces, watertight, 1 body). At 200 mm it is 89.2 x 57.0 x 200 mm. `intake/mesh.npz` is it welded,
  Z-up, front -Y, mm, with vertex rgb. Keep the 1.9 M density (at 200 mm its edges match ~0.8 M at 130 mm; F1 says
  never coarser). Report triangles per exported part (> 1 M makes the slicer offer to simplify: report, do not
  decimate blindly).
- Art: `approved/couple_green_saree_v2.png` (656 x 1008; customer's original with bindi + nose ring:
  `input/customer_render.png`, LOCAL ONLY, never push it).
- Rough texture labels (seed only, never the answer): `scan_r1/rough.npz` (v, f, l: 0 white 1 green 2 gold 3 red
  4 skin 5 black; same face order as the GLB).
- Person split: `seg_r1/person.npy` (0 him, 1 her; same face order) from `tools/segment_couple.py` (graph cut along
  the contact, anchors documented in its docstring). **Change needed (RULES 5.14, glue joints not on the front):** his
  RIGHT hand that grips her right upper arm currently goes to HER with the cut at his gold cuff (a seam on the front).
  Give that hand to HIM so the joint is the palm/finger contact on her sleeve (hidden under his hand) - anchor the
  hand's skin and re-run, check the turnaround. His LEFT arm round her back stays his; its hand on her far shoulder is
  cut at his wrist behind her shoulder (back, OK). Show every seam on a front / 3/4 / back sheet in the report.
- Face metrics vs art (`tools/face_compare.py`, `faces/face_metrics.json`): her face ~4 % shorter than the art, eyes
  narrower; his mouth ~11 % wider than the art with a slight one-sided lift. Colour can help (designed lip line, eyes),
  never by sculpting the mouth (RULES never-retry list).

## Palette (JOB.yaml order = label index)
0 skin Apricot #E6BAA8 | 1 black #0E0E10 | 2 white Pure White #FFFFFF | 3 gold Yellow #FFCC33 | 4 green Grass Green
#00B51B | 5 red Red #BB1D11.
- Him: kurta white; stole green with gold border (both sides, also its back smear in the texture = design it from the
  front border, not the smear); dhoti green with gold border; bead chains gold (the art has a few green beads in his
  mala: gold is fine unless the sculpt separates them cleanly); gold cuff at his right wrist; shoes gold; hair, brows,
  glasses black. His left (back) sleeve is RED in Tripo's texture: it is white (kurta).
- Her: blouse red; saree green with red border (pleats, pallu over the left shoulder down the back); jewellery gold
  (2 necklaces, earrings, pendant); bangles green + gold stacks on both wrists as sculpted; shoes gold; hair + bun
  black.
- Semi-realistic eyes (RULES 4.10): sculpted opening, black iris 0.8 x visible opening height clipped by the lids
  (0.58 x + 0.4 mm lash if the opening < ~1.8 mm), thin upper lash, NO catchlight, same size and gaze both eyes,
  mirror-symmetric about the face's own plane (heads are turned: groom yaw 16.4 roll -10.7, bride yaw -12.7, from
  intake). His eyes are behind the glasses: rims must stay complete black, nothing black on lenses/cheeks (RULES 4.5);
  intake measured his openings L 5.42 x 2.8 / R 4.03 x 1.6 (glasses confuse it: measure on the sculpt yourself).
- Mouths: closed, lips stay skin, no black, no smile lines (RULES 4.3). Brows: the full sculpted shape.
- **Bindi**: flat red dot on her forehead, size/place from `input/customer_render.png` (memory bindi-always-flat-paint).
  If the customer render also has sindoor in the parting, add it as a thin flat red line; say what you did.
- **Nath (nose ring)**: owner asked for it "as in the photo" and "stronger and deeper so it won't break while removing
  supports": a designed beaded crescent on her LEFT nostril, gold, FUSED to the face (README "nath plan"), checked by
  `scripts/fragile_gate.py` with supports at the print tilt. It adds geometry: build it as its own step, keep the
  mesh watertight, one body.

## Print plan to keep feasible (rough, from texture labels)
- **Do this FIRST, before the detailed colouring:** her head may need 5 colours at one height at the tilt: skin,
  black (hair, brows, irises, lash), white (eye whites), red (bindi), gold (earrings, nath). 5 at one height = no
  plan (RULES 5.4). Label coarsely (incl. designed eye-white/iris areas, a bindi disc, the nath volume), re-plan him
  and her over turn x tilt. If either has no plan with <= 2 stops tilted (or any plan straight), STOP and return early
  with the colliding colours, heights and the options (e.g. bindi in black or omitted, nath at a pause, a smaller
  tilt, straight) - the owner decides; do not pick one yourself.
- Him 1 stop at tilt -45 when turned -45..-90 deg about Z; her 1 stop at -45 when turned +30..+90.
  Eye whites and the nath were not in that count: re-plan on your labels (`pause_plan`, `assign_heads_min_pauses`,
  `count_stops`; `scripts/group_orientation.py` ranks turn x tilt incl. face-up-ness). Tilt only with 0-2 stops.
  Hems/borders that make a pause: straight designed cuts so the pause gap is >= 1.0 mm (Gemini method).
- Soles: intake says only 34 % of the sole area is on the floor and a plane cut <= 1.5 mm cannot reach 80 % (RULES
  5.7). Measure per person after the split and propose (cut depth, or a thin flat pad) in the report - do not cut more
  than 1.5 mm without the owner.
- Glasses: fragile gate at the tilt with supports; the grandma v3 lesson (supports trapped inside lens openings ->
  blockers, `projects/family_70th_birthday/color/tools_ac/block_lens_supports.py`) applies at READY time; flag it.

## Tools (all on master now: codex/pipeline + gemini/pipeline were merged for this job)
`scripts/face_trace.py` (Codex three-way combine of the Gemini sculpt face stage), `face_trace_gemini.py` (Gemini
round 4, incl. `--polish-only`; the two versions conflicted, so both are kept: try both on the faces, keep the better
by renders + numbers), `hair_edge_score.py` (jagged hairline check; uses face_trace_gemini),
`weld_safe.py` / `rebuild_weld_corners.py` (conforming cuts without micro-edge degenerates), `crease_cut.py`,
`clothes_edge_cut.py`, `clothes_relief_cut.py`, `guarded_leaks.py`, `colour_cleanup.py`, `autocheck.py`, `circles.py`,
`object_score.py`, `contacts.py`, `face_primitives.py`, `mode_filter.py`, `decal_refine.py`, `kit.py` / `fig.py`
(soles, parts, export, gate), `preview_sheets.py`, `fragile_gate.py`, `scripts/speed.py` (GPU + all threads, RULES
8.6), the family `color_r14/` scripts (eyemap, eye_trace, pupil_fit, brow_trace, snap, cut, s4_hair, s5_skin) and the
couple `color_r6`-`r8` scripts. Copy job/family scripts into this folder and adapt; any model-specific code is allowed.
If you change a shared script in `scripts/`, run its selftest and say so.

## Rules for you
- Work ONLY in `projects/couple_green_saree/color_r1/` (writes elsewhere: none, except reading). Never touch other jobs.
- No Tripo / fal / any paid call. No hand-painting. No `git add -A`, no commits, no pushes (the coordinator commits).
- PC memory: start heavy steps with `scripts/f1/waitfor.py --ram 3` (`--orca` before slicing); one heavy job at a
  time; long runs in the background; read every log before re-running after a crash. Kill leftover python children
  before re-running (Windows).
- Every change: render it next to the grey sculpt AND from yaw 0 / +-35 / +-60 / +-90 / 180 for heads and hands
  before keeping it. Log what failed with numbers.
- Gate before you call it done: `fig.py gate --slice` on both exported parts + `verify_3mf.py` + `hair_edge_score`
  + autocheck; a FAIL is reported, not hidden; never weaken a check or declare a strand without saying so.

## Deliver (in `color_r1/`)
- `final_r1.npz` (whole coloured model: v, f, l, parent), `protect_r1.npy`, `person_r1.npy`.
- `parts/` him + her npz; exported 3MFs in `models/parts_r1/` (that one write outside your folder is allowed),
  with print notes (tilt, turn, pause heights, stop count) and gate logs.
- Renders: per person 4-side turnaround in filament colours (flat-lit, plain sweep), face close-ups at yaw 0 / +-35 /
  +-60 / +-90 next to the art crop and the grey sculpt, both hands, the nath close-up, the seam sheet.
- `REPORT.md`: method per feature, numbers before/after, every check run with its result, what failed and why,
  deviations from the art, open questions for the owner. Keep it factual and short.

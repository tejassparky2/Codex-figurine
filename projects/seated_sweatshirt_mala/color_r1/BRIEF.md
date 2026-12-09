# seated_sweatshirt_mala colour round r1: BRIEF (coordinator -> one worker, 2026-12-09)

Owner 2026-12-09: "for bust go for v2 matte beige" = OK to colour the Tripo model made from the v2 art, skin Matte Beige.

## Read first (in this order)
1. `docs/PROVEN_METHODS.md`: apply EVERY row that fits, without being asked. End the report with the row table
   (id / done or not / evidence / reason).
2. `projects/couple_green_saree/color_r1/LESSONS.md` (ranked lessons from every job) and its `s*.py` pipeline scripts.
3. The precedent bust: `projects/teal_shirt_bust/` (README, `color/tools`, `color/r2`). It printed well ("came out quick
   and good"). Re-use its tools and order where they fit; do not rebuild its files.
4. `docs/SCULPT_TRACE_METHOD.md`, `docs/RULES.md` (4.x colour, 5.x print), `docs/FRAGILE_PARTS.md`.
5. This job: `README.md`, `JOB.yaml`, `intake/measure.json`, `renders/model_vs_art.jpg`.

## Inputs
- Mesh: `models/bust_h35.glb` (sha1 16118fd4; 1,997,432 faces; 112.3 x 89.3 x 130.0 mm; 0 open edges; 2 bodies).
  `intake/mesh.npz` is the measured copy.
- Art (target look): `approved/seated_sweatshirt_mala_bust_v2.png` (shape), `art/bust_v2_matte_beige_v5.png` (the skin look
  the owner chose), `art/bust_v2_with_bindi.png` (bindi position and size: dot at (761,337) r 15 px on the 1254 px art).
- Style: SEMI-REALISTIC (memory printed-eye-construction): white eye socket, dark iris CLIPPED by the lids, no
  catchlight dot, thin dark upper lid line; natural brows; the face must match the art.

## Palette (4 heads, 130 mm, all layers 0.16)
| colour | spool | slicer hex | preview hex | where |
|---|---|---|---|---|
| skin | Matte Beige | #B79A77 | #C1A084 (as printed) | face, neck, ears |
| black | Black | | | hair, brows, moustache, irises/lid lines |
| white | Pure White | #F1ECE1 | | sweatshirt, eye whites |
| red | Red | #BB1E10 | | mala beads + string, bindi (FLAT paint, never a bump: RULES 3.6) |
Previews always in the as-printed colours (memory previews-in-slicer-colours), flat-lit front hero + turnaround.

## Steps
1. Clean: delete the 4,638-face floating speck (left of the shoulder). Plane-cut the base 0.4 mm so >= 80 % touches.
   Keep 1 body, 0 open edges. Mesh density per PROVEN_METHODS P3 (scale the edge length to 130 mm; never coarser).
2. PLAN BEFORE COLOURING (P1): count every designed feature (eye whites, irises, bindi, mala, brows, moustache) and run
   the turn x tilt scan with `assign_heads_min_pauses` + `count_stops` at -45 deg. Expected 0 stops with 4 colours.
   Tilt only with 0-2 stops. Write `color_r1/plan.json`. If the plan needs a stop or fails, stop and report.
3. Colour: trace every edge to the sculpt (C1): hair line, brows, moustache, lips (skin, no lipstick), eye openings,
   sweatshirt neckline rib, mala beads (each bead red on its relief; string between beads red), ears.
   Eyes per the semi-real rule above, measured on this mesh's openings (1.52 / 1.60 mm). Bindi: flat red disc on the
   forehead at the art's position, scaled from the art.
4. `scripts/colour_cleanup.py` (job `cleanup.json`) + autocheck; leak_score; despeckle. Never "fix" eyes with autocheck
   --fix (it wrecked eyes before). Zero hand-painting.
5. Fragile check on the mala beads at the print tilt (`fig.py gate --fragile` logic, no slicing): beads must be fused.
6. Renders ONLY (memory slice-only-after-approval): front hero (flat-lit, plain light sweep, as-printed colours),
   4-side turnaround (one locked lens), face close-ups at yaw 0, +-35, +-60, +-90 (RULES 4.8c), mala close-up, and a
   side-by-side with `art/bust_v2_matte_beige_v5.png`. NO export to READY, NO tilt_project, NO slicing: the owner
   approves the renders first.

## Output
- Work in `projects/seated_sweatshirt_mala/color_r1/` (scripts + `final_r1.npz` + `renders/`).
- `color_r1/REPORT.md`: what you did, numbers (faces, leaks, plan, stops), every render path, deviations from the art,
  what failed and why (with numbers), and the PROVEN_METHODS row table.
- Do NOT commit or push; do not touch other jobs; no paid steps; no customer names anywhere.
- Use the GPU and all CPU (scripts/speed.py). Heavy runs in the background; read logs before re-running.

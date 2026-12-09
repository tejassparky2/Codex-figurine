# couple_green_saree round r1h: BOTH brows traced on the sculpt (coordinator -> one worker, 2026-12-09)

Owner 2026-12-09: "Couple one eyebrows please trace geometry and color it measure and colors eyebrows with geom6".
Context: the customer asked to "match face as close as possible"; sheet `renders/face_match_check.jpg` (art | model).
Read "geom6" as the proven GEOMETRY-traced brow method of couple_gown_sherwani round 6 (`color_r6/s_brows2.py`, PROVEN
row C5, family r14 rule). Coordinator's interpretation; if a better-matching meaning turns up in the repo, say so.

## Read first
- `docs/PROVEN_METHODS.md` (apply every fitting row; report the row table), especially C5 (brows on the clay plateau
  incl. the pad walls, min-cut on creases, csmooth sigma 0.35-0.5, `hair_edge_score`, `face_trace.py --polish-only`).
- `projects/couple_gown_sherwani/color_r6/s_brows2.py` (+ `s_brows.py`, `relief.py`, `hmap.py`, `r6.py`, REPORT.md):
  the plateau trace = raised plateau above a thin-plate (biharmonic) base surface, outline snapped to the concave crease
  at its foot (watershed), smoothed; cut with `relief.paint_h` so the foot ring follows the steep brow walls.
- `docs/SCULPT_TRACE_METHOD.md`, this job's `color_r1/LESSONS.md`, `color_r1g/REPORT.md` (bride brows r1g: designed
  band on the pad crease; tails past the pad's serrated end wall went ragged) and `color_r1e/REPORT.md` (groom).

## Inputs (current state)
- Groom r1e: `models/parts_r1e/couple_green_saree-r1e-groom-U1.3mf` (+ the r1e npz the hero used: see
  `hero_r1f/prep_studio.py` / `color_r1d/r1d.py` `load`).
- Bride r1g: `models/parts_r1g/couple_green_saree-r1g-bride-U1.3mf` (+ its npz).
- Art: `approved/couple_green_saree_v2.png` (groom brows: thin, mostly hidden behind the frame top; bride: thin arched).

## What to do
1. MEASURE first, per brow (4 brows): the sculpted brow plateau (length, max width, height above the base surface,
   peak position along the length, gap to the glasses frame for the groom) and the current paint (area, width), in mm.
   Also the art's brow (length/width relative to the eye width). Write `color_r1h/brow_measure.json` + a table in REPORT.
2. TRACE + COLOUR: each brow = its WHOLE sculpted plateau incl. the walls down to the foot crease (no skin rim, no paint
   past the plateau). Old brow paint outside the plateau -> skin. Never touch hair, eyes (protect + 0.4 mm), glasses.
   Groom: the brow must read as a brow, separate from the black frame top (the r1e "heavy black band on the frame" is
   the complaint); if the sculpted brow is fused to the frame, show where and how wide the skin gap is.
3. If the plateau and the art disagree a lot (e.g. sculpt brow far thicker than the art), do NOT invent: render both
   (plateau-traced vs art-thin designed band on the plateau) and report the numbers; coordinator asks the owner.
4. Checks: autocheck 0 undeclared, hair_edge_score, face close-ups yaw 0, +-35, +-60, +-90 (RULES 4.8c), next to
   the r1e/r1g renders and the art. Joined studio hero in both skins (`hero_r1f/prep_studio.py` + `studio.py`).
5. Renders only: no READY file, no tilt_project, no slicing (owner approves first). Outside the brow boxes the meshes
   must stay identical (report the mm² changed outside).

## Output
`color_r1h/` (scripts, npz, `renders/`), `color_r1h/REPORT.md` with measurements, before/after sheets next to the art,
deviations, failures with numbers, PROVEN row table. No git commit/push; no other projects; no customer names.
Another worker (bust job) runs at the same time: use `waitfor --ram 3` before heavy steps (memory pc-memory-crashes).

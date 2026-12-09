# seated_sweatshirt_mala r1b: fix the r1 faults (coordinator -> one worker, 2026-12-09)

Input: `color_r1/final_r1.npz` (+ `final_r1_protect.npy`), scripts `color_r1/s*.py`, `tools/`. Read `color_r1/REPORT.md`,
`docs/SCRIPT_REGISTRY.md` (reuse listed scripts; new code only for GAP rows), `docs/PROVEN_METHODS.md`.
Art: `art/bust_v2_matte_beige_v5.png` (approved v2, Matte Beige). TIME BOX 45 min, checkpoint render at ~20 min.
Renders only: no export, no slice, no READY. No git. Change ONLY the items below; report mm² changed elsewhere.

## Fix list (in this order)
1. Eyes (r1 fault 1: polygonal iris, white spikes under the right iris, white slivers lash/iris). Refine the two eye
   windows 2 levels with `scripts/decal_refine.py` `refine()` BEFORE cutting, label faces by the mean of their vertex
   field (not the centre sample). Keep the r1 design (almond 7.15 mm, iris r 1.00, lash 0.42 square ends, no catchlight),
   but GAZE: the art looks at the camera; shift both irises the SAME way so the eyes look straight out from the bust's
   front view (the bust front is 12 deg off the face frame), white on both sides (PROVEN C3).
2. Brows: r1 brows are much thicker and blacker-looking than the art's thin brows. Use the family-of-3 (Gemini #00025)
   brow method, now the registry default: seed = a designed band matching the art (measure the art brow length/width
   relative to the eye width, like `couple_green_saree/color_r1h/brow_measure.json`), on the upper part of the sculpted
   brow; then `neon works/family-00025-v7/05_build_v10_polish.py` step 3 (0.35 mm wrap + top shelf 0.68 mm, n_z > 0.45)
   and `06_build_v11_macro_hairlines.py` `smooth_binary_contour` (14 passes, 1.35 mm halo, exact zero-contour split).
   Old brow paint outside -> skin.
3. Moustache: r1 is thick and droops low at the corners; the art's is a thinner, neat moustache. Same method: seed = a
   designed band from the art shape (measure it vs the mouth width), then the bevel wrap + smooth contour. Lips stay skin.
4. Nape hair/sweatshirt edge (6 notches): smooth with `smooth_binary_contour` in a halo on that boundary (labels
   black/white instead of black/skin).
5. Re-render: turnaround at ~1000 px tiles (no shoulder crop), hero, face close-ups yaw 0, +-35, +-60, +-90, 180 and
   35 deg above/below at ~50 px/mm, art side-by-side, eyes zoom. As-printed preview colours (Matte Beige #C1A084).
6. Checks once: autocheck (report only), hair_edge_score, islands, `scripts/view_sawtooth.py` with `--views=...` (the
   r1 argparse bug), fragile gate unchanged (mala untouched).

## Output
`color_r1b/` scripts + `final_r1b.npz` + `renders/`. Reply with the report text (you cannot write .md): numbers per fix
(before/after), render paths, faults left, PROVEN row table, scripts reused from the registry.

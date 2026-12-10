# seated_sweatshirt_mala r1c: eyes + brows (+ moustache) TRACED TO THE SCULPT (coordinator -> one worker, 2026-12-10)

Owner 2026-12-10: "Bust eyes and eyebrows trace to geometry not matching to photo trace and color to geometry perfectly
like how glass frame of family been colored". So the rule for this bust is the OPPOSITE of r1b's art-width bands:
every face feature is coloured exactly where the SCULPT has it, the outline on the sculpted edge (foot crease), like the
family 70th glasses frames (one connected raised object, outline re-cut on its own sculpted edge:
`docs/SCULPT_TRACE_METHOD.md`, `projects/family_70th_birthday/color_r14*`, `frames.py`, `s6_finish.py`).
TIME BOX 45 min, checkpoint render at ~20 min. Renders only (no export/slice/READY). No git. Reuse
`docs/SCRIPT_REGISTRY.md` scripts; read `docs/PROVEN_METHODS.md`.

Input: `color_r1b/final_r1b.npz` (keep its nape fix, specks, mala, bindi, hair, shirt). Tools: `color_r1/tools/`
(eyefit, hmap, relief, ffcam, rv), `color_r1b/b1_fix.py` (SDF + conforming_cut driver), couple_gown_sherwani
`color_r8/s_brows2.py` (plateau trace above a biharmonic base, outline snapped to the foot crease) with the r1h fix
(seed from each brow's OWN paint, never a ball that can catch hair: `couple_green_saree/color_r1h/h1_brows.py`).

## 1. Brows = the WHOLE sculpted brow pad
Trace each pad with s_brows2 (raised plateau, walls down to the foot crease), outline smoothed (sigma ~0.06-0.1 mm),
cut with `pipeline/conforming_cut.py`. No skin rim on the walls, no black past the foot. Old paint outside -> skin.
r1 measured the pads at 10.5-10.7 mm long, median 1.78-1.87 mm wide: expect about that. If the crease ring does not
close, fall back to the plateau above the base surface (relief threshold) and say so with the numbers.

## 2. Eyes = the sculpted eye
- White = the sculpted eyeball surface inside the lid crease (eyeball-sphere fit `eyefit.py`, rms ~0.05), outline on
  the lid edge where the sphere meets the lids (not a designed almond).
- Iris: if the sculpt has an iris/pupil (a disc, dimple or ridge on the eyeball: check a relief map of the eyeball
  residual), trace THAT outline. If not, keep the r1b iris (round, shared gaze shift) and say there was none.
- Lash: the sculpted upper lid margin band (the lid rim, measured on the height map), black, >= 0.40 mm; no lower lash
  unless the sculpt has one. Keep `decal_refine` 2-level refine in the eye windows + mean-vertex labels (r1b fix).
## 3. Moustache = the WHOLE sculpted moustache (same rule; r1b left 3.13 mm² of raised strands in skin)
Raised moustache relief above the lip/skin base, outline on its foot crease; lips stay skin.

## Checks + renders
Outside the feature boxes ~0 mm² changed; 0 open/non-manifold; hair_edge_score; autocheck (report only); islands;
view_sawtooth `--views=...`. Renders (Matte Beige preview #C1A084): face close-ups yaw 0, +-35, +-60, +-90, 180,
35 deg above/below at 50 px/mm as grey sculpt | r1b | r1c; hero; turnaround (1000 px tiles); art side-by-side.
Reply with the report text (numbers per feature: area, length, width vs r1b; render paths; faults; PROVEN row table).

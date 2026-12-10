# seated_sweatshirt_mala r1g: SMALLER brows + moustache, sized like the ART (25 min HARD box, renders only)

Owner 2026-12-10 on r1f: "For bust reduce the eyebrows and mustag so it looks like art". Input `color_r1f/final_r1f.npz`
(eyes/pupils approved in r1f: do NOT touch eyes, lashes, bindi, hair, mala, shirt).
Art: `art/bust_v2_matte_beige_v5.png` (see `color_r1f/renders/r1f_art_vs_model.png`). In the art the brows are thin,
natural brows; the moustache is a thin trimmed moustache along the upper lip edge that ends at the mouth corners
(it does not hang down past the mouth like the clay). The painted features now are much heavier than the art.

Method (reuse `color_r1e/e1_smooth.py`, same designed-stroke + conforming cut + mean-vertex machinery, env knobs):
1. Measure in the art, relative to the eye width (inner to outer eye corner, both art and model): brow max thickness,
   brow length, brow tail taper; moustache height at the centre, at the ends, and its width (corner to corner), and
   its gap to the lip. Map those to the model head frame using the eye width + eye centres (and the mouth corners of
   the sculpt for the moustache). Report the art numbers and the r1f numbers side by side.
2. Brows: same centre line as r1e (on the sculpted brow), radius scaled down to the art thickness, length to the art
   length, same tapered tail; both brows identical profile.
3. Moustache: designed smooth shape from the art proportions, mirrored about the mouth centre, sitting ON the sculpted
   moustache along the upper lip; everything black outside the new shape -> skin (the clay strands outside become
   skin; say so). Smooth outline (gauss), no hairs/spikes.
4. Conforming cut, labels by mean vertex field; specks pass (f5_specks.py), view_sawtooth on the head.
Renders (prefix r1g_): art | r1f | r1g side by side at the hero front (use `color_r1f/f6_hero.py` camera) and at the
owner view (`f2_renders.py`), face close-up, plus hero + turnaround of r1g. Look at them yourself before replying.
Report numbers (areas brows L/R + moustache before/after), checks, crop paths. No git, no export.

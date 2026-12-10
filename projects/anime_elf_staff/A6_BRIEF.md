# A6 brief: eye lash colour must follow the CLAY exactly (owner 2026-12-10). Opus xhigh, HARD BOX 35 min, checkpoint at 15.

Owner on `work/renders/a5_hero_v1.png`, circles on the OUTER side of BOTH eyes (outer corner spikes + outer lower lid lash
bumps): "So much jagged please follow the clay geometry". Image: `work/renders/owner_circles_a5_eyes_jagged.jpg`.
Compare `work/renders/a5_eye_sides.png`: grey clay rows vs flat colour rows. The clay has clean, smooth shapes (upper lid
ridge + spikes; outer-corner curved spikes; 4-6 separate small lower lash bumps). The colour does NOT trace them: ragged
outer liner edge, fragments and blobs at the right-eye outer corner, dots that are not the bump shapes.

Goal: every black lash/liner edge on the outer half of both eyes = the FOOT LINE of the clay relief, smooth, 1:1.
Start mesh `work/figure_a5.npz` (keep orb/cuff/button and everything outside the two eye windows unchanged).
Read A5_REPORT.md, A4_REPORT.md, docs/PROVEN_METHODS.md; reuse work/tools/a5_eyes2.py, a5_fill.py, a4_eyes.py.

Method (what worked on the bust moustache today; per-face 3D labels and 3D majority filters left jagged fringes):
1. Per eye, face frame (the a4/a5 frame), height map at >= 60 px/mm of the window, z-buffer (front of the lid).
2. Relief = height minus a smooth base (large Gaussian / morphological opening ~0.8-1.2 mm); lash mask = relief >
   threshold chosen from the grey render so each spike/bump comes out as ONE clean shape with its foot line. Tune per
   eye, show the mask over the grey clay (`a6_dbg_mask_L/R.png`) and check it matches before painting.
3. Black = lash mask UNION the existing liner band and iris (do not change iris, catchlight, sclera unless the clay rim
   says so). Smooth the union (Gaussian sigma ~0.04-0.06 mm, threshold 0.5), SDF, conforming cut with the SDF on visible
   faces only; label faces from the cut. Fill enclosed skin islands < 0.3 mm2 inside the black; remove black fragments
   not on any clay relief (that is the jagged look).
4. Faces hidden from the front camera (steep spike sides): label by nearest visible neighbour across the same relief
   component, so side views stay clean (check yaw +-35 / +-60).
Printable: no black line < 0.35 mm wide; tiny bumps that are real clay are fine (declare at the gate).

Outputs (prefix a6_, never overwrite a5_*): `work/figure_a6.npz`; renders `a6_eye_sides.png` (same layout as
a5_eye_sides.png: grey | flat per yaw 0/-20/+-35/+-60, both eyes), `a6_eye_overlay.png` (flat colour with the clay
relief outline drawn in red on top, front and y-20, both eyes; edges must coincide), `a6_hero_v1.png`, `a6_eye_close.png`
(art | A5 | A6). Renders only: no export, slicing or git. Report = row table (item | done/not | mm2 | reason) + chain.

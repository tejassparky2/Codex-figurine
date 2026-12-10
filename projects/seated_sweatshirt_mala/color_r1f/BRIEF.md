# seated_sweatshirt_mala r1f: same pupil (iris) size in both eyes (20 min, renders only)

Owner 2026-12-10 on r1e: "ok but pupil size are different on 2 eyes". Everything else in r1e is approved; change ONLY
the irises. Input `color_r1e/final_r1e.npz`. r1c traced the sculpted iris dishes: radius 1.71 (L) / 1.83 (R) mm,
projected iris 5.19 / 5.90 mm² (different lid clipping too) - `color_r1c/c1_trace.py` (eyes stage), `color_r1c/work`.
Do: one shared iris radius for both eyes (the mean ~1.77 mm, or what makes the VISIBLE (lid-clipped) iris areas equal
within 5 % with centres still on the sculpted dish +-0.1 mm), same gaze both eyes, white on both sides as now. Rebuild
the iris faces with decal_refine (if edges > 0.08 mm) + conforming_cut + mean-vertex labels; the rest of the eye
(white, lash), brows, moustache unchanged (outside the eye boxes 0.0 mm² change).
Report: iris r, visible iris mm² L/R, white L|R widths, view_sawtooth on the eyes, crops grey | r1e | r1f at the owner
view + face yaw 0/+-35, eye close-ups. No git, no export.

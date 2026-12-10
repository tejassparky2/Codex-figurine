# A6 report (2026-12-10, worker Opus xhigh, ~20 min; renders only)
Owner: "So much jagged please follow the clay geometry" (outer halves of both eyes). Result `work/figure_a6.npz`
(2,439,618 faces, 0 open), from figure_a5.npz; only skin<->black in the two eye windows changed.
Chain (work/): `IN=figure_a5.npz tools/a6_probe.py` (80 px/mm face-frame height maps) -> `STAGE=apply IN=figure_a5.npz
OUT=figure_a6.npz tools/a6_eyes.py` (relief = h - grey_opening 0.7 mm; edge at relief 0.05; upper >= 0.12, lower >= 0.18
so the thin lower-lid rim stays skin; smooth 0.07 mm; conforming cut; hidden spike sides from nearest relabelled face
<= 0.35 mm) -> tools/a6_renders.py, a6_corner.py.

| Item | Done? | mm2 | Note |
|---|---|---|---|
| Outer liner + spikes follow clay | DONE | L +3.73/-3.09, R +8.84/-5.71 | blends into A4 inner liner 0.4-1.4 mm from iris centre |
| Lower lash bumps = clay shapes | DONE | 3 per eye | thin lower-lid rim left skin |
| Hidden spike sides | DONE | L 0.76, R 1.07 | checked yaw +-35/+-60 |
| Islands in eye windows | DONE | 59 fixed, 1.07 | |
| A5 art stroke at R upper-outer (no clay) | REMOVED | | follows the clay, per owner |
| R outer wing tip | PARTLY | | ~0.1 mm serration where the front camera grazes |
| Corner notches without a clay ridge | PARTLY | | liner keeps lid-margin width there |
| Inner half of eyes | NO CHANGE | | A4 designed liner |
| Thin tips < 0.35 mm | NOTE | L 0.36, R 0.22 | real clay: declare at the gate |
LESSON (with the bust moustache): colour sculpted features from a face-frame HEIGHT MAP relief mask (height minus a
grey opening) + smooth SDF + conforming cut. Texture lashes do not sit on the clay lashes (tripo_texture_face.png).

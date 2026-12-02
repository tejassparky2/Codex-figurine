
## v7 natural hands (2026-11-30, owner: "Hand don't looks good looks twisted please correct it")
The v6 SDF hands read as flat starfish paddles with a wrist lump and two seam rings on the other forearm.
- Raised hand: back to the ORIGINAL Tripo hand (cupped, palm up, like the art) from cs_r18, plus a little finger
  (`tools/add_finger.py`, BASE 2.7,4.9,68.0 DIR 0.84,0.25,0.42 LENS 2.3,1.7,1.35 RADS 1.55,1.45,1.32 CURL -24) -> cs_f2.
- Other hand: `replace_hand.py` CURL 14 SPREAD 0.3 (fingers together, relaxed), cut at the real wrist TCUT 0.5 (was -5),
  wrist stub WELLIP 4.8,4.5 -> 5.5,5.2 so it sits flush (no rings); stray 93 mm2 skin island -> navy; weld_tiny -> cs_r23.
- Taubin over the wrist crumpled it; not used.
verify_3mf passed on both 3MFs: 174.24 x 123.59 x 150.00 mm, watertight, 1 body. U1 file: skin 44.38%, black 34.09%,
white 12.29%, navy 9.24%. Pause unchanged (T4 navy -> red at 100 mm). v6 kept in versions/v6-sdf-hands-28nov/.
Downloads: Family-00025-U1-150mm-v7-natural-hands.3mf

## v8 other hand waving, palm to the viewer (2026-11-30, owner: "Humans should have 5 fingers, generate a reference from ChatGPT")
Reference: reference/family-00025-chatgpt-5finger-ref.png (ChatGPT edit of approved/family_solidhair_v4.png: no bracelet,
round neck, both baby hands 5 digits). Its raised hand matches ours. Its other hand drapes down over the mother's arm, but on
this mesh the forearm runs backwards behind the elbow, so a hanging hand is hidden from the front (tried F 0.12,0.22,-0.97 and 0.65,0.15,-0.74).
Chosen: palm facing the viewer, fingers up, thumb toward the body, so all 5 digits read from the front:
replace_hand F 0.12,0.15,0.98 N -0.15,-0.98,0.15 CURL 15 SPREAD 0.4 (rest as v7) -> island to navy -> weld -> cs_r24.
verify_3mf passed both: 174.24 x 123.59 x 150.00 mm, watertight, 1 body; U1 skin 44.48 / black 34.03 / white 12.27 / navy 9.22 %.
Downloads: Family-00025-U1-150mm-v8-5-finger-wave.3mf (v7 kept in versions/v7-hand-up-30nov/).

## v9: NEW Tripo H3.5 model (2026-11-30, owner: "Use this for tripo 3.5", "Paint it")
Art: approved/family_roundneck_5finger_v7.png (ChatGPT edit of the owner's art: round neck, 5-digit baby hands, no bindi
bumps, no baby dimples, hair loop removed). Tripo task 0525f468 (60 credits), GLB regen_h35/h35_0525f468.glb, watertight as
exported (no convert_model). Colouring in Codex-figurine `claude works/family-00025-r5/` (tools/ there):
prep.py (1.5 M faces, cut z 0.5, 150 mm) -> label_r5.py (graph cut; dad side split x < -17+0.63*max(y+2,0); no navy on
dad, beard bottom forced black) -> finish_r5.py (tee shadow -> white, islands inside garments, baby brows from clay,
dots) -> hairline.py (smooth hairline under the sculpted curls) -> contour_split -> eye_maps.py + decal_refine (designed
eyes: white opening, big iris clipped by lids, lash line; round dots) -> export_family.py.
verify_3mf passed both: 186.03 x 106.62 x 150.00 mm, watertight, 1 body; U1: skin 39.01 / black 35.61 / white 17.37 /
navy 8.01 % faces. Pause: upright 100 mm (navy ends 96.8, red bindi starts 126.6); tilted -34.5 deg: pause ~120 mm
(navy ends 98.6, bindi 143.0). Baby forehead dot prints white -> paint red. Not sliced.
Downloads: Family-00025-U1-150mm-v9-tripo-h35.3mf. v8 kept in versions/v8-hand-patched-30nov/.

## v10 clean edges (2026-11-30, owner: "fix colour leaks, smooth edges, remember what we did for the previous model")
r5 chain, now: label_r5 (lam 9) -> finish_r5 (+ enclosed-island rules) -> hairline -> frames.py (thin = frame, near the
existing frame only; cheek shadow under the lenses -> skin; baby hair streaks under mom's chin -> black) -> modefilter.py
(0.5 mm, 60 %, 3 passes) -> contour_split --t-iter 10 -> eye_maps + decal_refine --levels 3 -> export_family.
verify_3mf passed both: 186.03 x 106.62 x 150.00 mm, watertight, 1 body; U1 skin 39.74 / black 35.38 / white 16.82 /
navy 8.06 %. Pause unchanged (upright 100 mm; tilted -34.5 deg ~120 mm). Downloads: Family-00025-U1-150mm-v10-clean-edges.3mf.

## v11-neon strength check (2026-12-01, owner: "strong enough to survive support removal and shipping?")
File: Downloads/Family-00025-U1-150mm-v11-neon.3mf (Gemini build, from v10-neon). 182.77 x 123.59 x 150 mm, 1,957,394 faces.
- print_gate: paint_color, 4 filaments (#E6BAA8 #0E0E10 #F1ECE1 #17254F), 0 non-manifold (also after welding),
  flat bottom 98.6 %, max 4 colours per height at -34.5 deg. Gate "FAIL" = 2 black islands ~22 mm2 inside skin at
  head height (front), border off-crease -> probably designed brows/decals; not checked by eye yet.
- Project settings: tree supports, build plate only, 3 walls, 10 % infill, 0.16 mm layers.
- `scripts/strength_check.py` (inscribed-ball thickness, calibrated within 5 % on rods/plates):
  < 0.6 mm 0.09 % of surface, < 1.0 mm 0.52 %, < 1.5 mm 1.36 %. Thin parts: BOTH adults' glasses frames
  (rings ~0.8 mm deep, min 0.4, standing off the face, temples 1-1.5 mm); a 3.5 mm round disc 0.7 mm thick near
  mom's neck/ear; slivers at the flat-cut bottom edge. Fingers (baby and adult) measure >= 1.5 mm.
  Renders: projects/family_portrait_compare/strength_v11/.
- **Compared with the PRINTED file** (versions/r3-before-28nov/Family-00025-U1-150mm.3mf; printed, survived support
  removal and delivery): thin area < 0.6 / 1.0 / 1.5 mm = 0.08 / 0.48 / 1.30 % (printed) vs 0.09 / 0.52 / 1.36 % (v11).
  The glasses frames are the SAME geometry (min 0.40 / median 0.80 mm in both). New in v11 only: two white T-shirt
  sleeve-hem lips (~0.8 mm edge, attached along their length) and two tiny skin webs at fingertip contacts
  (0.1-0.5 mm slivers, cosmetic). Verdict: v11 is as strong as the print that survived. Renders: strength_printed_r3/.

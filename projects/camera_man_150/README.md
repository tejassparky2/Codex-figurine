# Camera man, Pixar, 150 mm (urgent order, dispatch by 23 Dec 2026)

Owner 2026-12-21 ~17:00: "3d model urgent order need to dispatch by 23rd 150mm" + the art (approved/camera_man_art.png, 805x1953;
upscaled locally to camera_man_art_4k.png 1401x3400 with scripts/upscale_art.py).
Art: Pixar man, grey wavy hair, thin metal glasses, navy shirt (sleeves rolled), camera on two black straps (silver top, black body, red dot,
lens), black belt + silver buckle, blue jeans, black shoes, black watch, left hand in pocket.
Tripo: task 5afc5653-92da-488e-9c60-33c32c6d236a (models/tasks.json), 70 cr, 2050 -> 1980.
Watch: glasses = fragile (docs/FRAGILE_PARTS.md, glasses-must-be-fused), camera straps thin, red dot = flat paint.

## Colour round 1 (2026-12-21 ~17:15-18:00, owner: "see how we previous did kick girl family of 4 and 3 pixar soon use those method", "make glass strong")
quick_start.py camera_man_150 --from couple (beach tools). Body = Tripo texture snapped to the art colours (color_r1/tools/t0_tex.py; it was cleaner
than the part map here) -> t1_body.py (shirt above / jeans below the belt at 62.5 mm, red only on the camera, islands < 1.2 mm2) -> clay_snap ->
face: heads.py frame from intake measure.json (origin between the eyes), f_face.py OP = intake eye outlines, irises at the texture iris, r 1.75 mm,
catchlight upper left, no teeth (closed smile); f_face changed to keep grey hair / glasses / shirt (it was built for dark hair) -> c1_clean.py
(face islands < 3 mm2, protected eye designs kept) -> c2_fix.py (nose-pad black -> grey, lens glass -> black, black texture patches on the jeans -> jeans)
-> edge_all.py -> work/h3.npz (2.15 M faces). Pictures renders/r1_*.
Palette: skin Matte Beige, black, Pure White, grey = Simply Silver (hair, glasses, camera top, buckle), shirt Royal Blue, jeans Bright Blue (shelf,
open spool, hex not measured; render #3A5F9E), red (camera dot).
NEXT after the owner's OK: leak_sheet + bare_edge, glasses strength (three_men ready/s2_rims.py way: deeper rims + thicker arms, hidden from the front),
fragile gate, soles, pause plan at -45 deg (7 colours), tilt_project, tower left (x 15 y 150), check_ready, publish. U1 slot: after Dad, ~07:10 Tue.
r1b (owner circles: "So many color leaks on frame and few dot of black in eyes"): c3_glasses.py = frame by GEOMETRY (ray thickness < 1.4 mm in the
glasses box -> grey; 42 k faces, 6.5 k were skin + 3.5 k black from the texture), f_face thin-white-sliver rule OFF (it turned < 0.5 mm white slivers
beside the iris black = the owner's dots). Chain: f_face -> c1_clean -> c2_fix -> c3_glasses -> edge_all -> work/h3b.npz. Pictures renders/r1b_*.

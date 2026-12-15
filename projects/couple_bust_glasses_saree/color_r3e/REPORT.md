# Couple bust r3e, groom eyes + chin strip (owner circles owner_circles_r3d_eyes.jpg: "Still don't fit whole eye correctly"). Saved by the coordinator. Commits ea8d617, 8022fbb.
Cause of 3 failed tries: r3c, r3d AND the eye_rules checker traced only the CORNEA dome (~3 mm wide) as the eye opening.
New trace (tools/e1_eyes.py OPEN=sphere, hero front camera yaw 0, glasses hidden, 100 px/mm, frames_front.json): cornea surface fit ->
sclera surface on a ring round it, grown outward -> almond shape (rows of the cornea, column top/bottom move <= 2 px, may only narrow
outside the cornea, stop at the corner pinch). Opening 5.35 x 1.81 (viewer-L) / 4.98 x 1.93 mm (r3d ~4.1 wide); skin -> eye 5.33 / 6.35 mm2.
Failed: single surface fit (cornea only, 2.7 mm), unlimited sclera growth (temple, 8.7 mm), lid-groove barrier, lid-line paths.
Iris: mean height 1.87 >= 1.8 -> RULES 4.10 0.8 x: r 1.496 mm both, clipped, centred, white sides 1.17 / 0.99 (0.58 x would be ~1.08: owner question).
Lash 0.45 band full upper lid + flick (eye_rules lash PASS). Corner wedges 4 -> 2: viewer-L inner 0.373 mm2 (tapers over 0.5 mm, sub-nozzle),
viewer-R outer 0.141. Chin strip: tools/e2_chin.py lip line fit through the beard top edge, bay -> black 1.53 mm2, smoothed (e3, max dev 0.13).
face_features.eye_corners tried, NOT adopted (white flecks on the lower lid, skin dots; CLI --parts corners also re-cuts 110 k face edges).
Gates groom: face_gate FAIL 8/15 (r3d 10/15); clay_check HOLD uncoloured 0, spill 0.198, off-crease 15.25 mm (r3d 17.6), face: only the
viewer-L brow edge 1.275 mm; eye_rules FAIL 4 (measured vs its own CORNEA opening 3.14 / 3.30 mm: checker needs the same trace fix, a shared
tool change for Fable per the 2026-12-15 rule).
Renders color_r3e/renders/: r3e_eye_trace.jpg, r3e_hero_front.png (r3d top / r3e bottom), r3e_hero_front_full.png, r3e_faces.jpg,
r3e_eyes_glasses_on_off.jpg, r3e_chin.jpg, r3e_corner_wedges.jpg. Parts color_r3e/parts/groom.npz (3,190,364 faces), bride = r3c.

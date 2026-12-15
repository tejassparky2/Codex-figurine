# Couple bust r3h, groom beard DESIGNED (owner 2026-12-16, 4 circles on owner_circles_r3g_beard.jpg: "All should be stable and uniform"). Renders only.
Start color_r3g/parts/groom.npz; bride = r3g copy (untouched). Run: run_r3h.sh. Only skin -> black changed, 41.29 mm2, 33,905 faces; lips, teeth, nose,
glasses, eyes, brows: 0 faces changed.

Method (new shared tool `scripts/beard_outline.py`, selftest 14/14, SCRIPT_REGISTRY row): the outline is DRAWN, not traced from strands.
Hero front camera (world yaw 0; u = world x, v = world z), 60 px/mm. Three regions, each a centripetal Catmull-Rom spline through
control points (tools/h1_spec.json) closed inside the existing black:
- cheek_L: leaves the left cheek edge tangentially, sags to z 89.85, joins the moustache's outer end, runs over its top peak and closes the
  notch beside the nose wing. 15.97 mm2.
- cheek_R: same construction on the other side (sag z 88.22). 14.43 mm2.
- lip_lower: ONE lower-lip line from the left mouth corner to the right one, ~0.3-0.7 mm outside the sculpted lip; skin below it -> black. 10.89 mm2.
Faces are labelled by the nearest visible-surface sample of that camera (KD-tree, reach 0.5 mm), so grazing faces and hidden strand walls
follow the design: no seam at yaw +-35 / +-60 (renders/r3h_mouth_yaws.jpg). No triangle cut: edges here are 0.048 mm median (99 % < 0.13 mm),
below print resolution. New skin islands: 0 over 0.003 mm2.

| Circle | State | Evidence |
|---|---|---|
| 1 moustache left end does not join (skin notch) | DONE | cheek_L: notch + gap closed; part of 15.97 mm2 |
| 2 skin pocket at the left mouth corner | DONE (art/owner overrides the smooth cheek clay) | cheek_L 15.97 mm2 (pocket ~7 mm2 of it) |
| 3 skin wedge under the lower lip, left | DONE | lip_lower 10.89 mm2: one smooth lip line, the right bottom corner rounded the same way |
| 4 skin pocket at the right mouth corner | DONE | cheek_R 14.43 mm2 |
| Two sides matching | PARTLY | mirror check in the face mid-plane: cheek lines differ 0.46 mm mean (first try 0.65), max 1.93 mm at the ends (the left line runs on over the moustache peak; the right one does not) |
| Moustache TOP edge between the two ends (wavy, clay strands) | NOT changed | not circled; ask the owner if he wants it drawn too |

Why not exactly mirrored: the sculpt is not symmetric. The mouth is tilted (left corner z 89.1, right 87.95) and the left moustache end sits
~0.6 mm higher above its corner than the right. The two cheek lines were built by the same rule and moved toward each other (left sag
lowered 0.2, right raised 0.37 mm); an exact mirror would leave a gap or a step at one moustache end.

Gates (groom): face_gate FAIL 8 printable of 15 = identical to r3g/r3e (brow tail, eye corner wedges, hair wall rim; none on the beard).
clay_check HOLD: uncoloured 0, spill 0.343 mm (r3g 0.198; 2 findings vs 1: the design paints smooth cheek clay black on purpose), off-crease
15.25 mm (= r3g). Not run: export, slice, eye_rules (eyes untouched).

Paths: parts color_r3h/parts/{groom,bride}.npz; renders color_r3h/renders/final/{r2_hero_front.png, r2_turnaround.jpg, faces_crop.png};
renders/r3h_beard_before_after.jpg (r3g | r3h | clay: whole mouth + each circle at yaw 0 / +-35), r3h_mouth_yaws.jpg (yaw 0 / +-35 / +-60),
r3h_design.jpg (outline yellow on the clay, the other side mirrored in cyan, r3g edge red).

# The owner's head for the Y on the studio wall (own wall piece, no order)
Owner 2026-12-28 14:20: "Wall one let's print y one first then couples". U1. Pictures and model are of a real person: local only.
- Art `approved/head_v4_local.png` (ChatGPT, redrawn from `studio_wall/sitters/wall_me_v3_local.png`): hair in ten big solid clumps, black iris + white dot, white teeth + red tongue, no lip colour.
- Tripo 898a550b-55bc-4a59-9160-f1aa9e0a3c77, 55 credits (H3.5, Ultra, 2 M, 2K texture, PBR off; the same with 4K + PBR shows 70). 0 open edges, one body, hands really grip an edge.
- `cut.py`: 95 x 56 x 110 mm (the top edge of the Y's left arm is 95 mm with its rim), back cut flat 34.5 mm behind the inner side of the fingers. Y front = 33.2 mm from the wall (20 mm tubes + 13.2), fingers hang 5.2 mm over the rim, 0.7 mm air + 1 mm tape. `on_y.py` proves it on the real sign parts.
  FOAM TAPE on the flat back (61 cm2), NO SCREW: the old electric box is straight above, cables may run down behind the head. It must hang on the wall, not on the Y (the Y is only hooked on two screws).
- `smooth_mark.py`: a 3 mm stamped ring on one finger refilled. LEARNT: read the ring's middle off a close-up first; the first two tries flattened the fingertip.
- Colour `color_r1/`: `tex_cut.py` (10 s, almost right at once: flat art with clear colour edges = clean texture) -> `f1.py`, spot_fix s1 + s2 (lid slivers, last teeth) -> `f2.py` (inner edge of the collar flaps black up to the fold; mouth corners red up to the rounding of the lip) -> `edge_finish.py` -> `on_y.py` (crumbs under 0.3 mm2 joined) = `work/final2.npz`.
  LEARNT: `spot_fix.py` loses against smooth clay without a fold (mouth corner, s3): use the direction the clay looks (normal towards the middle of the mouth > 0.9) instead. The leaks at the collar and in the mouth corners showed only from 45 degrees, not from the front.
- Checks: `art_face.py` 30 rows, all 0.1-0.3 mm edge shifts or shadow in the picture; `face_lines.py` DOT 0, the rest wanted overlap or under 0.2 mm; `off_fold.py` the rest lies on the hidden underside; 11 zoom sheets looked at. Watertight, one body.
- 4 colours, no swaps: black, skin, white, red. Skin asked: Matte Beige (nearest to the shaded face of his own printed mini, my pick) or Apricot.
- NEXT after his OK: slice upright / tilted (the flat back may carry all supports), fragile check, file for the U1. Then the couple for the swing (55 credits, OK given in the same message).

## Print file (owner 2026-12-28 ~14:45 "Yes do"; skin not named = my pick Matte Beige)
`ready/r2/WallHead-U1-tilt45-READY-v1.3mf` (also in PRINT NOW): 9 h 47 by the slicer (about 9 h 15 real), 606 layers of 0.16, skin 50 g (owner 15:1x: "i will be using apricote not matte beige" = APRICOT in the same file, nothing rebuilt), Black 90 g, White 4 g, Red 3 g, NO stops.
| Position | Time | Supports on the face | Wide layer steps on the skin of the face |
|---|---|---|---|
| Upright | 10 h 14 | 669 mm2 (eyes, nose, mouth) | 1 % |
| **Leaning back 45** | 9 h 47 | none on the face (one hair lock from below) | 3 % |
| Leaning 60 | 12 h 49 | mouth | 5 % |
| Flat on its back | 7 h 34 | mouth | 6 %, right in the middle of forehead and nose |
- `teeth_back.py`: the row of teeth hung free, the slicer put 62 mm2 of support on the teeth and tongue. A red wedge (373 mm3) from the back lower edge of the teeth into the tongue = 0 support in the mouth, not seen from the front. LEARNT: do this on every open smile with free teeth before slicing a leaning file. The seam needs the new faces found by distance > 0.0008 mm (0.02 left white saw teeth).
- `shift.py`: figure 24 mm forward, else it ran into the tower (tower stays behind, Y 178-232; figure Y 60-164).
- Checks: check_ready PASS, 26 of 26 owner rules, 240 face places looked at, 0 starts in the air, fragile gate PASS, verify 1/1, print lines of the face looked at (`print_top.png`): round pupils, dots alone.
- `scripts/owner_rules.py`: a U1 file whose name starts with "Wall" now runs through every figure rule; only the 130/150/180 size row is answered by itself.

---
name: printed-eye-construction
description: How to build figurine eyes that the user accepts - clean shapes on the sculpted socket, iris fills eye height; texture-following eyes were rejected repeatedly
metadata:
  type: feedback
---
User rejected (2026-11-18, garland maroon job) every eye that followed Tripo's texture or its sideways-looking sculpted eyeballs ("eyes worst", "take reference from the pixar one i gave you").
What finally matched the art + printed references (projects/style_reference/printed_eyes_example*.jpg):
- white = the sculpted eye opening itself (connected white + iris faces, lash band removed); NOT a fitted ellipse (spilled onto lids = goggle look);
- round solid black iris centred in the opening, radius = opening half-height (fills eye height, white only at the sides);
- white shine dot on the ART's side (couple: upper-left; default upper-right only if the art has it there), ~0.26 x iris radius; black outline hugging the socket, 0.9 mm on top for the bride, 0.65 mm groom, 0.2 mm bottom;
- check in a 3/4 hero, not just front - big white sockets read as startled.
**SEMI-REALISTIC faces (owner, 2026-11-21: "worst minus points ... refer how we make eyes for semi realistic"):** small pupils in big white sockets read as dots and get rejected. Use the man-with-drink recipe (Codex-figurine `claude works/man-with-drink-r4/tools/detail.py`, realistic branch):
- the opening is white;
- a BIG round black iris, radius about 0.8 x the VISIBLE opening height (measured on man-with-drink: r 2.3 / h 2.8; 0.55 read as a dot on the barista), centred in the opening as seen from the front (ray-cast; the projected extent includes the upper-lid underside), clipped by the lids, so black fills the eye height and white shows only at the sides;
- the same radius on both eyes of a person, with the same gaze;
- a black upper lash line about 0.22 mm, cut along the smoothed lid curve;
- NO catchlight.
Realistic eyes are never big (owner, 14 Sep). CONFIRMED 2026-11-22 (barista): enlarging a smiling slit beyond the sculpt was rejected -- "why eye size so weird, I want same as customer approved". Keep the SCULPTED opening (no enlarging); then apply the rule above inside it (barista: r 0.91 on a 1.14 mm visible opening). Match the approved render's eye size, never a recipe's proportions. Tool: `claude works/family-00025/tools/roundify.py` (exact circle/curve cuts, watertight).
Code: projects/face_fix.py "socket eye" block. **How to apply:** for every new figurine face, build eyes this way from the start and show a face close-up next to the art before sending. See [[pixar-style-means-chibi]], [[verify-before-declaring-done]].

**Trace the eye OPENING on the sculpt, never only on the texture (army doctor couple, 2026-11-28).** Tripo's texture painted her right eye smaller than the sculpted socket. The traced paint left half the sculpted eye in skin; the owner circled it and also asked why the pupils looked different sizes. Render the plain grey sculpt from the front with a 0.1 mm grid and trace the lids there. Keep the iris radius the same in both eyes, and place each iris at the same fraction of its opening so both eyes look the same way.

**Same iris also needs the same opening height AT the iris** (owner, couple v7, 2026-11-28: "pupil size and shape is different on each eye"). An identical circle clipped by openings of 0.85 mm and 0.77 mm reads as two different pupils. Make the opening height at the iris equal in both eyes, matching the smaller eye's sculpted limit, then use the same r so both clip identically. Compare both eyes side by side at the SAME scale before sending.

**Turned heads: design the eyes in the FACE frame, not the world front view** (couple v7, 2026-11-28; her head was turned 34 deg and rolled 14 deg). In the front view the far eye is foreshortened, so 'matching' the eyes there gives them different sizes and shapes on the real face. The owner rejected this three times. Build the frame from the eye axis and the face normal, render the sculpt there, trace both sockets, and draw ONE mirrored almond plus the same iris for both eyes. Cut it back into the mesh. Script: projects/couple_army_doctor/fix_neon/faceframe.py + eyes_ff.py.

**PIXAR printed eyes, owner's reference prints (2026-12-01, "This are pixar"):** projects/style_reference/pixar_printed_owner_*.jpg/webp (hiker, single man in white shirt, couple, saree lady). Every Pixar job gets exactly this eye, never texture eyes and never brown irises:
- white almond socket = the sculpted opening;
- BIG round BLACK iris, radius ~0.52 x opening height, so it touches both lids; white shows only at the sides;
- one white catchlight dot on the side the approved art shows (owner 2026-12-04 "pupil white dot should be looking same side as art"; couple = upper LEFT), same side on both eyes, radius ~0.3 x iris radius;
- thick black upper lash line (~0.4-0.5 mm at 150 mm figure scale), no lower line; brows a solid shape.
Tool: projects/family_70th_birthday/color/eyes_pixar.py (design map + decal_refine).

2026-12-03 (teal bust, owner: "Is head direction is different from eyes direction i want them to be same"): the iris
gaze must follow the HEAD direction measured on the mesh (fit the face's mirror plane; irises mirror-symmetric about
it), not a sideways fraction copied from the art. See docs/RULES.md 4.10.

**Gaze on the ART's side when the owner asks (Kylo poodle, 2026-12-11: "make it look same side as art eyes", circled the missing white crescent).** Keep 4.9 sizes (iris 0.52 x opening height, catchlight 0.3 R on the art's side, upper lash only) but push BOTH irises the same way to where the art has them, so the white crescent sits where the art shows it (Kylo: left of both eyes; iris clipped 0.9 mm by the right edge). Check screen directions on a render: in rv/front camera screen-right = world +x; a wrong sign put the catchlight on the wrong side in round 1. Tools: projects/pet_kylo_poodle/tools/k2b_ball.py + k3p_cut.py.
Kylo r3 (owner circles, 2026-12-11): for this PET the owner removed the lash ("Clear black anything after that outline": the only black is the round iris) and asked for a truly round iris ("iris don't seems like right round": 0.48 x h with a 0.25 mm side clip, not 0.52 x h with a 0.9 mm clip). Never run indicator smoothing over a designed circle's edge (it went polygonal). Ask/try no-lash first on animal eyes.

**Light dot must stand free (owner's photo 2026-12-25, printed hugging couple: "the pupil looks jagged and not circle"):** at least 0.95 mm of black between dot and white; iris under 2.9 mm = no dot. `face_lines.py` lists it as DOT and check_ready fails; look at both eyes with `scripts/qa/printed_eye.py` (real print lines) before every print file.

**SEMI-REALISTIC white dot, printed and liked (owner 2027-01-02, family bust 15 cm: "Eyes good"):** round dot 0.69 mm on a 2.65 mm iris, upper middle, printed as its own white body (`projects/family_four_bust/ready/eye_parts.py`). He wants it a LITTLE bigger on the NEXT semi-realistic figure, not on this family: 0.85 mm = 0.30-0.35 of the iris (rule `eye-dot-semi`). Replaces "no catchlight" and "iris under 2.9 mm = no dot" above when the approved picture has a light dot. Pixar eyes unchanged.

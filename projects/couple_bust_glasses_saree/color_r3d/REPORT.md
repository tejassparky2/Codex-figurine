# Couple bust r3d, groom only (owner circles owner_circles_r3c_groom.jpg: brows, eye white on clay, uncoloured beard edges). Saved by the coordinator ~22:35. Commits 29e64e3, f82884f.
groom.npz 3,189,756 faces (bride = r3c copy). d0_glasses_mask.py: glasses-only mask 398,127 faces / 516 mm2 (r3 mask also held the
kurta: 555 k faces). d1_brows.py: dark texture (< 85) on the sculpted brow strands above the top rim, solid + smoothed: +13.8 mm2 black;
visible above the rim yaw 0/+-35/+-60 but only a thin band from the front (sculpt rises 0.5-1 mm above the rim; threshold 100 +4.6 mm2
same look; 115 painted the upper lids: rejected) -> owner question: thicker brow painted past the sculpt? d2_eyes.py: opening traced
between the lid creases on the clay, width 4.18 / 3.46 mm (r3c inner almond 3.0 / 3.16); skin inside -> white 2.72 / 1.62 mm2; iris
r 0.754 both (0.58 x 1.30), centred, white both sides; lash 0.45 band + flick. d3_beard.py: clay beard strands from 3 side views, skin
gaps within 1.2 mm of the edge -> black +29.9, inlets < 1.3 mm +12.3, islands ~1 mm2; csmooth on 4 crops; nose/lips protected. Mouth:
moustache top, moustache-lip edge, corners smoothed + gaps filled. Sweep yaw 0/+-35/+-60 at 60 px/mm found a moustache hole + inlets: fixed.
OPEN: chin skin strip ~1 x 1.3 mm under the lower lip at the R mouth corner (inside lip protection). Failed tries: auto threshold on the strand
map (nothing), hole fill (lips black 256 mm2), unmasked side views (nose edge read as beard).
Gates groom: face_gate FAIL 10/15; clay_check HOLD uncoloured 0, spill 0.379, off-crease 17.6 mm (r3c 0 / 0.198 / 14.25; it scored the
r3c beard gaps 0: needs a beard-strand-gap detector, d3_beard rule is a candidate); eye_rules FAIL 6 (vs the checker's inner-almond outline).
Renders color_r3d/renders/r3d_groom_fixes.jpg, r3d_faces.jpg, r3d_hero_front.png, r3d_sweep_60px.jpg, r3d_hero_brows_r3c_top_r3d_bottom.png.

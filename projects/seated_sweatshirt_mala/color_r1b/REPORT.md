# seated_sweatshirt_mala r1b: fixes to r1 (Opus xhigh, ~37 min, renders only)

Final `color_r1b/final_r1b.npz`: 1,302,636 faces (compact at export), 0 open / 0 non-manifold, 1 body.
skin 5,764 mm² 13.7 %, black 10,543 25.1 %, white 23,948 57.1 %, red 1,726 4.1 %.

1. Eyes: decal_refine.refine() 2 levels in the eye windows + conforming_cut + mean-vertex labels: round irises, lash
   notches 7 -> 0, slivers 2 -> 0. Gaze: one shared shift -0.78 mm along the head right axis; bust-front iris fraction
   0.452 / 0.450 (art 0.41 / 0.49; r1 0.56 / 0.56; eyeball-sphere rule -1.10 over-shot to 0.407).
2. Brows: art-width SDF band on the upper pad edge + conforming_cut (no Gemini wrap). Length 10.5-10.7 -> 8.46-8.58 mm
   (art 8.45), median width 1.82-1.95 -> 1.36-1.37 (art 1.44); 3D area 55.3 -> 30.2 mm². ~2 mm of sculpted pad beyond the
   art length stays skin-coloured relief.
3. Moustache: band 1.3x art width (2.62 mm, tips 0.9) on the relief ridge, never below the lip border; old droop
   (19.0 mm², not in the protect mask) cleared. 3D area 88.6 -> 72.4 mm²; lowest point 1.30 mm below the corner chord -> 0.
   88.9 % of raised sculpted strands covered (3.13 mm² left skin). Still heavier than the art: the sculpted moustache is.
4. Nape: the edge is hair|skin (no hair|sweatshirt edge). Gemini 06 smooth_binary_contour, 6 passes, 1.35 mm halo, only
   > 20 mm behind the face plane: notches 6 -> 0 (try 1 from 3 mm made new hairline notches; discarded).
Also: speck merge 74 pieces < 0.05 mm² (0.134 mm²).

Checks: islands < 0.5 mm² skin 5 -> 0; hair_edge WARN -> OK (all zones 0 notches); autocheck 116 -> 92 findings, the
same 2 >= 0.5 mm² as r1 (head-side strand 0.78, mala strand 0.55); view_sawtooth head PASS, neck zone 1 spot 0.0112 mm²
(moustache left tip, 2 tries); fragile PASS.
Faults left: moustache left-tip spike; moustache right side follows the sculpt downturn; brow pad ends in skin relief;
one shared gaze cannot match both art fractions; 0.6 mm² skin bit near the image-left eye (from r1); irises black.
Renders `renders/`: r1b_hero, r1b_turnaround (1000 px tiles), r1b_art_vs_model, r1b_face_vs_art, r1b_face_sheet,
r1b_face_y*_e* (50 px/mm), r1b_eyes, r1b_brows_mouth, r1b_nape, r1b_before_after.
Registry GAPs answered: polygonal iris (refine 2 levels + mean-vertex labels), nape edge (06 smoothing behind the face).

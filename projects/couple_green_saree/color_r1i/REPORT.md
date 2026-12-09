# couple_green_saree r1i: brows (Opus xhigh, ~25 min, renders only)

Result: groom = designed art-width band cut with pipeline/conforming_cut.py (mean 0.67 / 0.69 mm, length 5.56 / 5.24 mm,
art 0.65-0.86 x 4.7-6.0; skin gap to the frame >= 0.29 mm). Bride = r1g brows unchanged (0.47 / 0.48 mm, art 0.36-0.48;
4.57 / 4.20 mm long, art 5.0-5.5). Final meshes: work/groom_i6.npz, work/bride_i5.npz (= r1g).

## Family-of-3 (Gemini #00025) brow method, reused as-is: FAILED here (2 tries)
- 05 step 3 wrap adds ~0.35 mm per free side + the 0.68 mm top shelf: bride mean width 0.47 -> 1.21 (2.5x the art);
  groom 0.64 -> 1.18 (heavier than r1e 1.02).
- Groom glasses frame fused in the face mesh within 0.8 mm of the brows: 1.35 mm halo 52,196 faces -> 1,955 after the
  0.80 mm keep-off (3.7 %); locked/free boundary made spikes (smoothing-only B: mean 0.84, max 1.43).
- Groom brow area slivers (17,010 faces aspect > 10; 254 with an edge > 0.5 mm): face-centroid seed painting spiky.
- Bride 0.11 mm mesh, 4-face-wide band: smoothing erodes the ends (4.57 -> 4.24, 4.20 -> 3.62 mm) and loses the
  sub-triangle r1g cut.
Use it only when the art brow is >= ~0.7 mm wide, no glasses within 0.8 mm, and no slivers.

## Checks
Outside the brow boxes: groom 0.0002 mm², bride 0; eyes/frame 0. 0 open / 0 non-manifold. autocheck 0 undeclared both.
hair_edge OK (groom brows wiggle 0.097, 0 notches; bride 0.185, 0 notches). view_sawtooth: groom 2 spots left after one
--fix (0.0139 mm² R inner hook, 0.0065 L); bride 3 old r1g spots 0.011-0.015 mm².
Open: groom R inner-end hook; L upper edge follows pad lumps; L max 0.88 (> 0.86); bride brows shorter than the art;
r1e frame top edge ragged (unchanged).
Renders: renders/r1i_groom_brows.png, r1i_bride_brows.png, r1i_groom_front.png, r1i_bride_front.png,
r1i_hero_studio_apricot.png.

# Glue-line covers for the printed saree couple (owner 2026-12-19)
Owner: "Thin can we cover with extra print as we did with family of 6 mom?" then "Just make extra gold piece for front
hand and extra white shirt for back hand". The bride still stopped short of the groom (thin line at both wrists), and the
two pieces did not hold with instant glue (advised 2-part epoxy: it fills the gap).

- Tool: `scripts/auto/seam_cover.py` (new, shared): a strip CLR 0.10 mm above the outside surface, THK 0.8 mm, WIDTH 2.4 mm
  centred on the seam (glue-cap boundary of the first part), kept on the visible side (--keep / --slack), largest pieces.
- Front gold ring: `--centre=-9.22,-12.01,130 --radius 9 --keep=-0.2,-1,0 --slack 6 --seam-labels 0 --label 3 --min-frac 0.01`,
  then `pick.py front 136` (drops the separate hand-to-chain seam piece). 117 k faces, 3.5 x 6.5 x 9.9 mm.
- Back white sleeve end: `--centre=32.25,14.75,151.83 --radius 9 --keep=0,0.3,1 --slack 4 --seam-labels 2 --label 2 --min-frac 0.2`,
  326 k faces, 47.6 mm3, 17.2 x 10.2 x 6.0 mm in print frame.
- Fit: closest figure surface point 0.081 mm from each strip (nothing inside the figure).
- Picture: cover_pieces.jpg (sent). Print files only after the owner's OK (single colour each: A1 or U1).
- First tries that failed: seam from all skin seam edges (tail ran up the back of the hand); gold-labelled seam edges only
  (picked the chain, not the cuff: the cuff edge on the groom part borders a thin skin rim, label 0).

## v2 (owner, photos after gluing: "The gap is more big then before so match it with right dress extension and send next a1 print file")
- Wider and looser: `--width 3.6 --thk 0.9 --clr 0.25` (same centres/keeps; front `pick.py front 136.5`). Picture `cover_pieces_v2.jpg`.
- `a1_make.py` (pymeshlab quadric to 40 k faces, watertight, max move 0.03 mm) -> `scripts/a1_base_project.py ... enable_support=1 layer_height=0.16`.
- `A1/SareeCouple-GoldCuffCover-A1.3mf` gold #D9A520: Bambu Success, warning empty, 31 layers, 9 min, 0.2 g, supports on. verify PASS.
- `A1/SareeCouple-WhiteSleeveCover-A1.3mf` white #F4F4F2: Success, warning empty, 45 layers, 11 min, 0.3 g, supports on. verify PASS.
- Not fit-tested on the print; the real gap was not measured (photos only).
- One plate (owner: "give both in one a1 plate"): `a1_plate.py` -> `A1/SareeCouple-Covers-1plate-A1.3mf`, gold slot 1 + white slot 2, print_sequence by object (1 colour change, 232 mm purge), Bambu Success, warning empty, 13 min, 0.3 + 0.8 g, supports on, verify PASS.

## Result on the print (owner photos 2026-12-19): FAILED
- Gold cuff cover: rough, lumpy, support stub at the top end, not tight to the cuff; reads as twisted wire ("What is this").
- White sleeve cover: ragged frilly edge, and a chalky white that does not match the kurta ("what is this and different white"): the A1 white spool is not the U1 Pure White the kurta used.
- No-support try: Bambu warns floating regions on the gold piece (curved 0.9 mm strip has no flat side). `orient_nosup.py`.
- LESSON: a 0.9 mm curved strip is ~2 extrusion lines at 0.4 mm nozzle: every bump and support mark shows. Covers this small are not a good fix; print on the SAME printer/spool as the part they continue, thicker (>= 1.2 mm), smoothed, or use paint.

## Flat strips (owner: "Make flats only let me bend curve after print but no support")
- `flat_strips.py`: stadium strips 3.6 x 0.8 mm, 2 gold 22 mm + 2 white 36 mm (lengths from the curved covers + spare to trim), one object, gold slot 1 #EFC13A Silk Gold, white slot 2 Pure White = the groom spools (A1 white did not match).
- `tilt_project.py ... --tilt-x 0 --support-base 0` on the Grandpa template -> `A1/SareeCouple-FlatCovers-U1-READY.3mf` (name has A1/ folder only by location). verify PASS. check_ready: 5 layers all 0.16, 0 M600, 3 m 34 s, 0.42 + 0.43 g, NO support in the G-code; RESULT FAIL only from the fail-closed rule "< 10 layers = broken slice" (expected for a 0.8 mm flat part; rule left as is).
- Bend: warm with the heat gun / hot water ~70 C a few seconds, wrap on the wrist, trim, glue.

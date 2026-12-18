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

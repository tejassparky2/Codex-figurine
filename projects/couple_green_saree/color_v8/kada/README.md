# Groom front-wrist gold kada (owner 2026-12-19)
Owner: "make gold jewelry for his hand like watch we made rather then dress continue even gap in back works fromt is main".
Replaces the failed curved covers (../cover/README.md).
- `measure.py` (glue caps), seam points from g_D cap/outside edges -> `frame.npz` (axis = seam plane normal [0.81,-0.586,0.016], u up, w back).
- `sections.png`: the wrist sections are OPEN at the back (wrist sits against his kurta / her arm) -> no closed or snap ring.
- `build_kada.py -0.4`: union of sections t -2.25..+2.15 (seam spans t -1.95..+1.81), back closed at w 0.3, filled; CLR 0.20, THK 1.10;
  front half-ring ends at w -0.4; kept 0.3 mm off every other body; groove 0.45 x 0.30 mm in the middle = two stacked kadas.
  Result 11.4 x 14.6 x 4.4 mm, 0 figure vertices inside, 0.55 mm to the nearest other geometry. Glued on (no snap).
- Pictures `kada_before_after.jpg` (front, +-35). `make_file.py` (quadric 60 k faces) -> `tilt_project.py --tilt-x 0 --support-base 0`.
- `SareeCouple-GroomGoldKada-U1-READY.3mf`: Silk Gold #EFC13A head 1, ring axis vertical, 28 layers all 0.16, 2 m 36 s, 0.19 g,
  0 supports in the G-code, verify PASS, check_ready PASS. Not fit-tested on the print.

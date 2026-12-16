# Round r3p (2026-12-16): the two spots found by the Tripo comparison (owner: "fix both spots on bust")
Renders sent, waiting for the OK. NO print files. Both watertight, 1 body. Nothing changed outside the two boxes (0.00 mm2).
| Spot | Cause | Fix | Result |
|---|---|---|---|
| Orange on his jacket beside her blouse | NOT paint: the r2 person split ran up to 1.05 mm off the crease, so a rim of HIS jacket (26 + 4 mm2) was part of HER piece, which has no brown filament | `tools/p1_fix.py`: prism 1.35 mm under the rim faces, bride minus prism, groom plus prism (manifold3d, labels by face id, new contact = cap) | split on the crease; glue_fit PASS 0.273 mm3 (unchanged); groom +12 mm3 |
| Her sideburn | black stopped ~3 mm above the end of the sculpted strands | seed = Tripo colour-mode part, notch closing 0.7 mm, edge_cut 0.6 / 0.3 | 13.5 mm2 skin -> black, ends on the sculpted point |
Failed on the way: clay_snap on the rim (5.4 mm2 went back to orange = crumbs); a work box ending at z 88 (notch in the hairline exactly there).
Left: one ~0.3 mm orange crumb at the blouse edge and hairline pin marks (~0.1 mm) at the new seam: both under print resolution.
Not run: autocheck, B4 sweep, fragile gate, pause plan (before READY, after the OK).
LESSON: a colour that "leaks" onto the other person on a SPLIT model may be a split off the crease. Compare owner of the faces, not only the label.

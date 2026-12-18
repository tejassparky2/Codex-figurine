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

## v2 bangle (owner: "Make bangle correctly so it hides", photos: the line is at the cuff's hand-side edge, red shows through)
- v1 kada was WRONG (close-up `close_row.jpg`): axis = seam-plane normal (tilted), sized on the sleeve, big C with hooked ends, sat on the sleeve.
- v2 `build_bangle.py -10.9 -9.0 0.9 0.2`: axis = the printed gold cuff's ring normal (+x, forearm), sections x -10.9..-9.0 (straddles the cuff
  end at x -10.0..-10.5 and ~1 mm of the hand), back closed at y -12.6, spikes opened away, band trimmed to the cuff's own height z 123.4..135.4
  (else it climbs onto the thumb), no hook under the wrist. 1.9 x 5.1 x 12.0 mm, THK 0.9, CLR 0.2, 0 figure vertices inside.
  Picture `bangle_v2_before_after.jpg`.
- File `SareeCouple-GroomBangle-U1-READY.3mf`: 3 copies (spares), Silk Gold #EFC13A, axis vertical, 12 layers all 0.16, 1 m 46 s, 0.14 g,
  0 supports, verify PASS, check_ready layers/M600 OK. v1 file in old/. Not fit-tested.
- LESSON: take the jewel's axis from the printed ring next to the line (the cuff), not from the glue-seam plane; check close-ups at
  front/+-35 BEFORE sending (the v1 overview picture hid the faults).

## v3 = MOM WATCH METHOD (owner: "Please see how we made mom watch make same way")
- `build_bangle_snap.py -10.9 -9.0 0.8 0.2` (from build_watch2.py): hugs the wrist ALL round at constant 0.8 mm, CLR 0.2, outline smoothed
  (2 mm closing fills the step under the wrist), tips as far back as his kurta allows (y -13.1); widest inner chord 10.91 mm, opening 9.68
  -> clicks on (snap 1.24 mm, bending strain ~0.6 %, PLA ~3 %). 1.9 x 7.5 x 14.0 mm. 4 figure vertices within the clearance (negligible).
- `make_file_snap.py` -> `SareeCouple-GroomBangle-Snap-U1-READY.3mf`: 3 copies, Silk Gold, 12 layers 0.16, 1 m 51 s, 0.17 g, 0 supports,
  verify PASS, check_ready PASS. v2 file in old/. Pictures `bangle_v3_before_after.jpg`, `bangle_v3_alone.jpg`. Not fit-tested.
- Put on like the watch: from the front, push straight back over the wrist next to the cuff until it clicks; a dot of gel glue inside.

## v4 cuff rim (owner circled v3: "It looks off": flat bar taller than the cuff, apart from it; `owner_circle_bangle_v3_2026-12-19.jpg`)
- `build_rim.py 0.7 1.0 0.8 0.15`: x -10.9..-9.2 (overlaps the cuff end 0.7, covers 1.0 of the hand); inside = cuff end + hand drawn in ONE
  section image (the groom cuff alone is open where the hand fills it: `dbg_rim.png`), 2 mm closing; band clipped to the cuff's own height
  z 124.3..134.4; half-round edges (gaussian 9/5/5 voxels). 1.7 x 3.5 x 10.1 mm, 0 figure vertices inside. Glued against the cuff end.
- Reads as a third ridge of the cuff (`rim_v4_before_after.jpg`). `SareeCouple-GroomCuffRim-U1-READY.3mf`: 3 copies, Silk Gold, 11 layers 0.16,
  1 m 5 s, 0 supports, verify PASS, check_ready PASS. v3 file in old/. Not fit-tested.
- LESSON (owner circle): a cover jewel must match the HEIGHT and ROUNDNESS of the printed part it sits against; seen from the front it must
  never stick out above or below it. Check the front close-up against the neighbour's outline before sending.

## v5 rim round the cuff (owner circled v4 top + side: "Looks half cut just follow his cloths gold round"; `owner_circle_rim_v4_*`)
- v4 was clipped to a height box, so its top looked cut off. `build_rim2.py 0.65 0.45 0.7 0.15`: the printed gold cuff ring (largest gold
  component near the wrist) projected along the arm, its C closed against the kurta and filled = inside; rim = that outline + 0.15 clearance,
  0.7 thick, x -10.85..-9.75 (over the cuff end + 0.45 of the hand), open at the back; bottom-back tip trimmed (hook in l35). 1.1 x 6.3 x 12.6 mm,
  0 figure vertices inside. `SareeCouple-GroomCuffRim-v5-U1-READY.3mf`: 3 copies, Silk Gold, 7 layers, 59 s, 0 supports, verify PASS;
  check_ready FAIL only on its under-10-layers guard (part is 1.1 mm tall). v4 in old/. Not fit-tested.
- LESSON: a cover ring must follow the neighbour's own outline all the way round; never clip it with a box.

## Skin shims (owner 2026-12-19: "glue and put small fix size skin colored plastic inside by printing it", after I suggested trying the rim first)
- `build_shim.py 0.25 0.1`: flat C = cuff outer outline (eroded 0.25 so no skin shows past the gold) minus the hand outline at the cuff end
  (+0.1), open at the back (y > -13.1). 6.4 x 9.8 mm, thicknesses 0.5 / 1.0 / 1.5 along the arm (the real gap is uneven; he picks the one that fits).
- `SareeCouple-GroomWristSkinShims-U1-READY.3mf`: skin #E6BAA8, 2 of each, 0.23 g, 1 m 52 s, 0 supports, verify PASS; check_ready FAIL only on
  its under-10-layers guard (tallest piece 1.5 mm). Picture `shim_where.jpg`. Not fit-tested. Rim v5 stays the first choice.

## Skin filler v2 (owner: "Make it go perfectly inside that gap and fill")
- From the owner photo (cuff ~11 mm tall as scale) the real gap is ~0.5-0.7 mm wide, fairly even (v1 steps 0.5/1.0/1.5 too coarse). The model
  has no gap (the hand sits inside the cuff), so the exact width can only come from the print: a range of sizes + a wedge.
- `build_shim2.py 0.1 0.1 0.45,0.6,0.75,0.9 0.2`: outline = the cuff's full outer outline (EDGE 0.1) minus the hand at the cuff end, open at the
  back; thickness falls by 0.2 mm over the first 1.5 mm in from the cuff outline (thin inner edge leads, it wedges tight), flat bottom for printing.
- `SareeCouple-GroomWristSkinFill-v2-U1-READY.3mf`: skin #E6BAA8, 2 of each, 0.19 g, 1 m 32 s, 0 supports, verify PASS; check_ready FAIL only on its
  under-10-layers guard (at 0.16 mm layers the sizes print as ~3-6 layers). v1 file in old/. Not fit-tested.

## Skin filler v3 (owner: "See all photo ... compare all calculate correctly ... perfect fit which slides and goes in correctly with no look change from front")
- All photos reviewed (joint/owner: cut3_wrist, after_cut, gap, bigger_gap, glued, fit, bangle_gap, bangle_ref; kada owner_circle_rim_v4_*).
  The gap came from the owner's hand cuts so the bride piece could slide in (joint_path FAIL); it is not in the model.
- Measured on the sharpest close-ups against the gold cuff band (2.7 mm along the arm in the model, `gapzoom.png`): 0.4-0.8 mm, widest
  mid-height, red of her body visible through it (a through slot between the cuff end face and the hand).
- `build_shim3.py 0.05 0.12 <T> 0.16`: outer edge = cuff outline AND the hand's own outline just past the cuff end (flush, nothing proud:
  front render unchanged, `shim3_check.jpg`), band 1.2 mm deep (the hand stub inside the cuff is not a closed shape in the model), open at the
  back from y -13.98 so it slides over the wrist from the front; 0.16 mm thinner at the inner edge (leads in, wedges tight). 3.25 x 7.8 mm.
- 0.16 mm layers give only 0.16 steps, so this tiny part prints at 0.08 mm layers: sizes 0.44..0.84 (print ~0.40/0.48/0.56/0.64/0.72/0.80).
  `SareeCouple-GroomWristSkinFill-v3-U1-READY.3mf`: skin #E6BAA8, 2 of each, 0.14 g, 1 m 47 s, 10 layers of 0.08, 0 supports,
  verify PASS, check_ready --layer 0.08 PASS. v2 in old/. Not fit-tested.

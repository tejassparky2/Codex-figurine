# anime_elf_staff A2: staff SEPARATE with a perfect fit through both fists (URGENT)

Owner 2026-12-10: "Ok let's print staff seperate but i want it to fit perfectly". Why: 6 colours meet at the waist;
with the staff off the figure and hair in Pure White the figure prints 0 stops at -45 (A1_REPORT.md merge scan).
Read: A1_REPORT.md, A1_BRIEF.md, PLAN.md, docs/PROVEN_METHODS.md (S1-S3, F1-F6), docs/SCRIPT_REGISTRY.md,
docs/FRAGILE_PARTS.md. Start mesh `work/strong_a1.npz` (v f l rgb parent kind; staff axis + geometry in
`work/staff_geo.json`, builder `work/tools/a1_build.py`, manifold3d). Customer cosplay photo (local only):
`input/customer_cosplay_ref.webp`. TIME BOX 45 min, checkpoint to "main" at ~20 min. No colouring (A3), no
slicing, no READY, no git.

## Staff part (`work/staff_a2.npz`)
- Rod: the A1 4.5 mm rod along the fitted axis, but with a D-KEY: a 0.6 mm flat on the side facing the body (hidden
  behind the fists/rod) so the crescent can only go in facing front, and the flat is the print-bed face when the staff
  prints lying down. Keep crescent, gold collar, orb + neck, ribbon strips, bottom tip (as A1, Tripo faces kept where
  they carry the shape; designed faces get `kind`).
- INSERTION: the staff slides in from the TOP, bottom tip first, through the upper fist then the lower fist. So nothing
  below the upper fist may be wider than the rod's D-profile: check the bottom gold tip and the ribbon; if the tip is
  wider, slim it to the profile; if the ribbon hangs between the fists, keep it above the upper fist (report).
- Print pose: lying on the D-flat; the crescent then lies flat. Report the parts that need supports (orb, collar knobs)
  and that red+gold is 2 colours (0 stops).

## Figure part (`work/figure_a2.npz`)
- Remove the staff from the figure: everything outside the fists goes; inside each fist cut a D-socket = rod profile
  offset by the CLEARANCE (default 0.15 mm radial, i.e. 4.8 mm across) along the same axis, open at both ends of each
  fist (through-channel). Keep the fingers as the sculpt has them.
- Fist walls round the socket >= 1.2 mm everywhere; where thinner, add hidden material inside the fist/palm. Fingers
  that were fused to the rod in A1 must now stand on their own: S3 (>= 1.9 mm², no free span) on each finger.
- Leftovers from A1: twin-tail tips (right tip 0.97 mm² -> >= 2 mm², join to the cape/back with a hidden bridge at the
  back if they hang free), hair locks 1.0-1.7 mm², ear tip sections (>= 1.9 mm²), cape edge + skirt hem sheet thickness
  (measure; >= 1.2 mm, thicken from the inside if less).
- Socket printability at the -45 tilt: report the channel angle on the plate; a 4.8 mm channel should bridge without
  supports inside it (say if the slicer would put tree supports inside; Orca: can be blocked later).

## Fit coupon (`work/fit_coupon.*`)
A small single-colour test so the owner can pick the clearance on his U1 before the real print (~10-15 min print):
a block holding 4 short D-socket channels (clearance 0.10 / 0.15 / 0.20 / 0.25 mm, labelled by notches 1-4), each
~12 mm long, oriented as the real socket is at the -45 tilt, plus a 30 mm D-rod stub that prints lying on its flat like
the staff. Write the mesh + a plain single-colour 3MF with `scripts/mesh3mf.py` (no paint, no tilt project, no slice).

## Checks + output
1 body each, watertight, 0 non-manifold. Fragile gate (`scripts/fragile_gate.py`, -45, vox 0.25) on the figure; on the
staff lying flat. Pause plan with rough labels: figure (hair -> white) at -45, staff lying flat. Renders: figure turn
(5 views), fist close-ups with the socket (cut-away), staff alone in print pose, staff inserted in the figure (the
assembled look, front and 3/4). Reply with the report text, numbers, render paths, faults, PROVEN row table.

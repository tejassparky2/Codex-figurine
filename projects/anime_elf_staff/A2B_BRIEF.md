# anime_elf_staff A2b: natural grip (no sleeves), hidden key, leftovers, decimate (URGENT, 40 min)

Read A2 report notes below + A2_BRIEF.md + A1_REPORT.md. Start: `work/staff_a2.npz`, `work/figure_a2.npz`,
`work/a2_frame.json`, tools `work/tools/a2_*.py` (manifold3d). Checkpoint at ~20 min. No colouring, slicing, git.

Coordinator review of A2 renders (`a2_fists.png`, `a2_assembled_check.png`):
1. The 1.2 mm skin SLEEVES look like tan mugs round both fists: REJECTED. Remove them.
   Instead: a hand holds a staff with the rod showing between/around the fingers, so an OPEN C-socket is fine
   visually (the rod itself fills the gap). Make the fingers strong by thickening the HAND itself: a smooth outward
   offset of the fist/finger surface (normal offset with a smooth falloff, max ~0.5 mm, only on the hand faces near
   the socket) until the wall round the socket is >= 1.0 mm (report p1/median) — it must still read as the same hand.
   Where the hand cannot reach 1.0 mm, report it. Socket clearance stays 0.15 mm.
2. The D-flat shows from the figure's right (y90, whole visible rod). Turn the flat to face the BODY (about 68 deg
   from the current side, per your note) so it is hidden in every view (check y0, +-35, 90, 180, 270 with the flat in
   magenta). Print pose: the flat facing DOWN onto supports (contacts land on the hidden flat), the crescent then
   tilts and gets supports (gold, fine). Report support area on the flat vs on visible surfaces. If a shallower
   flat (0.4 mm) hides better, use it; keep the key working (rotation locked).
3. Leftovers (A1/A2): twin-tail tips (0.97 mm² -> >= 2 mm², hidden bridge to the back/cape if free), hair locks
   1.0-1.7 mm², ear tip sections (>= 1.9 mm²), cape edge + skirt hem sheet thickness (measure, >= 1.2 mm; thicken
   inside if less). Remove the A1 rod/ribbon remnants fused inside the upper fist that carry red labels.
4. Decimate the figure to ~1.0 M faces (scripts/f1/bambu_simplify.py per the registry, keep parent mapping / labels)
   AFTER the geometry is final, so A3 colours a light mesh. Keep the coupon as is (rebuild only if the key changes:
   then rebuild `fit_coupon` with the new flat orientation).
Checks: 1 body each, watertight, fragile gate figure at -45 + staff in print pose, assembled overlap 0. Renders:
fist close-ups lit (front, 3/4, side), assembled 6 views with the flat in magenta, staff print pose. Reply with the
report text + numbers + paths + PROVEN rows.

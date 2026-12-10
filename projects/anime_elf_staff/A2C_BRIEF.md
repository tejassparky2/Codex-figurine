# anime_elf_staff A2c: ROUND rod, hidden shoulder key, clean fists (URGENT, 35 min)

Coordinator review of A2b (`work/renders/a2b_fists.png`, `a2b_assembled_check.png`): with the staff in, the open
C-grip looks natural at y0 / y35 / y90: keep it. Two faults come from the D-flat itself:
(1) the flat shows along the lower rod from y270 (magenta), (2) tan PLATES of the old A1 rod stand ~5 mm out of the
upper fist and strips above/below the lower fist (the material kept behind the flat). And the 4.8 mm socket thins the
Tripo fingers (sculpted round a 3.0-3.8 mm rod).

## Design change (coordinator decision)
- ROD = ROUND, diameter 4.0 mm (was 4.5 D). The staff now prints lying down with layers along the rod (strong; the
  gate passed at 4.5 with margin; 4.0 = 12.6 mm² section >> 1.9). Re-run the staff gate in print pose.
- SOCKETS = ROUND through both fists, clearance 0.15 mm radial (4.3 mm). No flat anywhere.
- DEPTH STOP + ROTATION KEY hidden at the TOP of the upper fist: the staff above the upper fist (ribbon tie / collar,
  t >= ~29) is wider than the socket and seats on the top of the upper fist. Put a small key there: a 1.0 x 1.0 x 1.2 mm
  tab on the fist top (body side, hidden under the shoulder) and a matching notch (+0.15 clearance) in the staff's
  shoulder underside, so the crescent can only sit facing front. Both hidden when assembled; check 6 views.
  If the shoulder does not touch the fist top in the sculpt, extend the staff's ribbon/collar block down to it (red).
- FIGURE CLEAN-UP: remove ALL old staff material (Tripo rod + A1 rod + ribbon remnants) outside the hand's own skin:
  start from the RAW figure (`work/raw150.npz`, or strong_a1 if the A1 orb/ribbon are needed for nothing on the
  figure), mask = connected hand+arm skin components near each fist; everything of the old staff within r 3.0 mm of
  the axis that is not hand skin goes; then the round socket through the hands. No plates, no strips, no slivers
  (report the largest leftover piece near the axis outside the hands, must be 0).
- Keep the A2b hand offset (0.5 visible / 0.9 hidden) — with the smaller socket, report radial walls again
  (median, % rays < 1.0 mm) per fist.
- Coupon: rebuild for the round rod (4 channels 0.10/0.15/0.20/0.25 at the real lean, rod stub lying as the staff
  prints) -> `work/fit_coupon_a2c.3mf` + verify_3mf. Old coupons are void.
- Do NOT touch tails/ears/locks/cape/skirt: a parallel worker (A2d) makes those as ADDITIVE solids in
  `work/a2d_add.npz` that the coordinator unions afterwards. Do not decimate either (done after the union).
Output: `work/figure_a2c.npz` (full density), `work/staff_a2c.npz`, `work/staff_print_a2c.npz`, frame json.
Checks: 1 body each, watertight, assembled overlap 0, staff gate (print pose), fist gate items. Renders: the a2b fist
sheet layout (staff in + figure only, y0/35/90/-90 + cut-away) and assembled 6 views. Reply: report + PROVEN rows.

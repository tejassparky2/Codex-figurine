# seated_sweatshirt_mala r1e: SMOOTH, EVEN brows + moustache that still cover the clay strands

Owner 2026-12-10 on r1d (his view: `owner_r1d_view.jpg` in the job folder): "Not smooth and even see photo and other
bust model". r1d followed every strand tip, so the outlines are ragged: the image-left brow's inner end is a hooked
claw, the brow tails and the moustache edge are jagged, and the two brows have different widths and shapes.
Target = the photo/art (`approved/`) and the bust we printed (`projects/teal_shirt_bust`, owner happy): clean, smooth,
even outlines (a brow is a smooth tapered band; a moustache has a smooth upper arc + smooth lower edge along the lip
and smooth rounded tapered tips).

Input `color_r1d/final_r1d.npz` (eyes, nape, mala, bindi, specks unchanged). Reuse r1d/r1c scripts (head-frame grid,
SDF, `pipeline/conforming_cut.py`, renders c2/d2, checks d3, specks d5). TIME BOX 30 min, checkpoint at ~15 min.
Renders only, no git; change only brows + moustache.

## How
- r1d black (brow/moustache kinds) = the strands to COVER. Design a smooth shape per feature that covers them:
  per-vertex signed distance to the r1d region on the head-frame grid, smoothed hard (gauss ~0.5-0.8 mm, or a contour
  smoothing with a curvature cap), small dilation (<= 0.2 mm) so the strands stay covered; fill concave notches
  (closing ~1 mm); no hooks: the inner brow end is ONE round end; tails taper smoothly to a point.
- Even: each brow has a smooth width profile (widest ~1/3 from the inner end, tapering to the tail); both brows get the
  same width profile (mirror, matched to the wider-coverage need). Moustache symmetric left/right; curls kept, smooth,
  even thickness, rounded tips.
- Coverage: report % of r1d strand black covered (aim >= 95 %; skin left only at strand tips that stick out of a
  smooth outline) and skin -> black added.
- Conforming cut on the final outline; label by the mean vertex field.

## Report
Before/after crops grey | r1d | r1e: owner's view (bust front, like owner_r1d_view.jpg), face yaw 0 / +-35, each brow
end and each curl; hero; art side by side. Numbers: brow widths (median, max, L vs R), outline wiggle (hair_edge),
max curvature, view_sawtooth (smooth outlines should PASS), islands, outside-box change 0. Report text + PROVEN rows.

# Family 70th colouring experiments (leak_score.py; lower is better)

| id | method | face islands (mm2) | body islands (mm2) | ragged | verdict |
|----|--------|--------------------|--------------------|--------|---------|
| E0 | round 6 (face_geo + projection + thin_lock + islands) | 258 (11.1) | 899 (24.4) | 63.0 | baseline |
| E1 | E0 + 3D crease graph cut (crease_cut.py, mu/lambda 0.5) | 45 (4.9) | 665 (17.5) | 45.4 | KEEP: specks and edges, not whole objects |
| E2 | crease patches by dihedral (20/30 deg) | - | - | - | FAIL: soft creases leak, head = one patch |
| E3 | E1 + raised-object minority absorption (relief_objects.py) | 141 (16.7) | 765 (29.6) | 51.1 | FAIL: brows merged with forehead wrinkles, black spread |
| E4 | audit fixes (mouth windows, smooth teeth, 0.6 mm unbroken smile lines, no white on grandparents) + crease cut, thin_lock LAST | 445 (9.3) | 1065 (22.0) | 46.0 | order wrong: thin_lock specks after the cut |
| E5 | same, order islands -> thin_lock -> crease cut (frames locked in the cut) | 49 (8.3) | 669 (21.0) | 42.2 | KEEP: teeth bands, smile lines visibly better |
| E6 | E5 + corrections: curl fill (min_height 0.2), hinge brush, fringe art | - | - | - | curl fill overreached onto forehead (heights do not separate wrinkles from the lock) |
| E7 | E5 + face_geo "sculpted lock tips -> hair" (raised ribbons attached to hair above the brows) + hinge brush | 52 (9.0) | 672 (21.7) | 40.5 | KEEP: curl tip grey, boy fringe clean, hinge black |
| E8/E9 | E7 + mom's hem stripe plane cuts [52.9, 54.7] (art: top ends in a red stripe) | 52 (9.0) | 668 (21.6) | 40.5 | KEEP: shipped as round 7 |

Tools: leak_score.py (score), spots.sh + quick_view.py --view (owner's circled spots, 5 s), pick.py (pixel -> face),
corrections.json + corrections.py (bucket fill / brush / art), QV_MAGENTA_BLACK=1 (paint vs shading).
| E10 | + SAM 2.1 multi-view lifting (sam_lift.py, 15 views, hiera-tiny on the RTX 3050, ~5 s per target) for frames + teeth (apply_sam.py) | 1759 (15.3) raw | - | 44.2 | teeth become real tooth rows; raw votes speckly |
| E11 | E10 in the chain (thin_lock -> SAM -> crease cut) + lid black cleanup in touchup | 255 (10.2) | 872 (22.8) | 39.9 | frame specks locked by the cut |
| E12 | crease cut locks only frame pieces >= 1 mm2 | 35 (3.4) | 652 (15.9) | 38.7 | grandpa under-eye strokes: SAM added lids (front masks include lenses) |
| E13 | SAM frame additions only within 0.6 mm of the drawn frame; SAM teeth -> one smooth band (close, fill, open) | 19 (2.8) | 636 (15.4) | 44.1 | KEEP: shipped as round 9 |
| R10 | cap-bust recipe: refit brows (cubic centre + quadratic thickness), SAM teeth fitted to one corner-pinned crescent, no smile lines (owner), no black in closed mouths, crease cut locks every face matching the design | 1274 (9.1) | 1890 (21.7) | 57.8 | FAIL: the design lock froze specks |
| R11 | design lock only inside uniform design (0.15 mm), not skin; mouth locks only pieces >= 1 mm2, mouths not design-locked; grandma's lower lens rim kept out of the closed-mouth "no black" rule | 14 (2.15) | 630 (14.7) | 37.1 | KEEP |
| R12-R19 | lens lines: lens-hole clearing, depth gap, geodesic opening (thin hidden lines), frame-volume rule (painted the boy's cheek blue, reverted), frame-object min-cut | 12-23 | ~630 | 35-38 | lines stayed: wrong diagnosis (thought hidden) |
| R20 | pick.py on the line: the faces ARE front-visible; the front design's frame is ~0.5 mm wider than the rim, so cheek seen just past the rim was painted frame and locked. frame_depth_check: design-frame pixels that see a surface > 2.5 mm behind the nearby frame front are cheek | - | - | - | still blocked: the +-5.5 mm eye boxes protected the line faces |
| R21 | protect only the eye DRAWING (eye_cls >= 1, +0.2 mm), not eye boxes; frame-object seeds skip cheek pixels; crease cut locks eyes/design only where the front camera sees them | 12 (2.0) | 628 (14.6) | 36.6 | KEEP: lens lines gone in front, 3/4 and side views |
| R22 | grandma's rolled cuffs: above the cuff edge (z 9.1 / 8.95, radius step 7.0 -> 7.8 mm) skin visible from outside -> white; hidden ankle kept (planecut.cuff_fix) | 12 (2.0) | 637 (14.8) | 36.6 | KEEP: shipped as round 10 |

Lesson (R12-R21): pick the defect pixel and print the face's label, visibility, depth and lock status BEFORE writing a rule;
five rules were built on the wrong diagnosis.
| R23-R34 | round 11 owner circles (buckle, pocket, temple strand, eye corner, moustache, girl brow+lock, girl thumb, mom brows, teeth, boy fringe/neckline/pockets): contact_cut.py | 13-15 (2.1) | 615 (14.6) | 36.8 | circle fixtures 12 -> 15 of 31 |

Round 11 lessons (measured with Fable's circles.py / object_score.py):
- plain crease min-cut in a band: OK for hand-in-pocket only; teeth edges got MORE ragged (fixtures regressed), buckle frame
  went black, the girl's thumb went pink -> not a default.
- front top-hat thresholds fail on small parts on curved surfaces (buckle stands 0.3 mm proud on a belt dropping 4.4 mm).
- designed primitives fitted to the texture's rough shape work (buckle = rounded rectangle of the silver ring minus its
  opening); "in front of the base" for a thumb on a shirt; crease-limited grow for sculpted brows bigger than the paint;
  a designed hairline (straight across a lock) + brow curve through picked ridge points.
- apply every 2-D design to the front SHELL (faces within 1 mm behind the visible surface), never only visible faces,
  then run crease_cut: visible-only painting fragmented 3D edges and made ~1500 specks.
| R35-R41 | round 12 owner circles via Fable's tools: circles.py from-screenshot (66 stubs), contacts.py grow (dad/mom brows+teeth, moustache), proud (girl elbow, mom hair tip; cuff|pocket DROPPED: painted trousers blue), refit grown brows/teeth as designed shapes, outline smoothing (girl jaw, mom temple, boy fringe), girl brow = hairline design + primitive stroke AFTER the crease cut, front-limited brush for a skin hole through the girl's hair, despeck.py | 3 (3.2) | 600 (16.3) | 35.4 | fixtures 50/97 (r11 model 54/97 on the same set; regressions = dad teeth edge wiggle 0.14-0.20 after filling the mouth, by owner request) |

Round 12 lessons: grow then REFIT (grown edges copy hairs/tooth bumps); designed strokes go AFTER the crease cut (the cut erases
thin designs on smooth surfaces); proud fails on hair (bumpy base); a skin hole through hair is connected to the neck behind.
| R42-R47 | round 13 (20 owner circles, "auto check all"): scripts/autocheck.py (render check, 6 views) + scripts/regularize_labels.py smooth_mm (3D Gaussian majority, mm-isotropic) in r13_chain.sh: cuff_ring, hair/skin 0.9+0.3 mm (brow bands excluded), teeth 0.5, dad sideburns cut to the art, brows 0.35, lashes 0.2, thumb, 3D despeck. Dropped: graph-diffusion regularize (wavy contour cuts, 7 fixtures regressed), global 0.45 pass (jagged stripes/highlights), autocheck --fix (2494 -> 4297 findings), art snap of hairlines (grey streaks) | 7 (3.3) | 479 (12.8) | 38.5 | fixtures 55/114 (r12: 52/114); autocheck 1128 (r12: 1281); round-13 circles with a finding 14-15/17 |

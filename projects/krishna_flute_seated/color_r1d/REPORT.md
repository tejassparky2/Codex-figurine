# Krishna r1d (worker report, saved by the coordinator 2026-12-15 ~17:20; worker 26 of 60 min)
Final mesh work/krishna_r1d.npz (1,849,586 faces, r1c label order, carries `rgb`). Renders only (no 3MF / READY / slice).
Chain: d0_tex.py -> d1_beard.py -> d2_brow.py (SIDE -1, +1) -> face_features --parts corners --corner-length 0
--refine-edge 0 --no-clay-snap -> bump_gate --fix --fix-majority gold,green --fix-from skin,yellow,black --fix-vote
--fix-min-share 0.6 -> d5_islands.py --fix.

| # | row | state | evidence |
|---|---|---|---|
| 1 | beard round the mouth | DONE | skin lobes beside the goatee 20.68 -> 13.24 mm2 (64 % kept); designed smooth lip|beard line (clay gives no edge there: r1c edge already on the strand boundary). check/d1_chin_cmp.jpg |
| 2 | brow tails | DONE | per-brow pad follow in a 55 deg view, outer half only; R fragment 0.141 mm2 gone, gate 0.304 -> 0.236; L strands at -60/-90 fixed too |
| 3 | eye corners variant A | DONE | wedges R 0.141/0.021 -> 0/0, L 0.438 -> 0.007 mm2, no black join. check/d3_eyes_cmp.jpg |
| 4 | beads one colour | PARTLY | two-colour gold beads 82 (179.9 mm2) -> 16 (87.4); green 20 -> 3; tiny yellow islands in gold 36 -> 0. New opt-in bump_gate --fix-vote / --fix-min-share (plain --fix turned a green-strand bead and a 35 mm2 bead+flute+skin piece gold; --fix-beads dropped). Open: mostly-black 8 (29.4), yellow 12 (48.1), skin 5 (5.8); gold beads in the green strand at the L shoulder (art: green) |
| 5 | crown edge | NOT DONE | rim clean at print resolution (check/d4_crown.jpg); crease cut not retried; 0.2 mm smoothing and a spike filter failed; gold flecks 0.2-0.5 mm on hair by crown beads remain |
| 6 | gates | DONE | below |

Gates r1c -> r1d: face_gate 11/13 FAIL -> 9/10 FAIL (corners 0.579 -> 0; brow tail R 0.304 -> 0.236, L 0.031 -> 0.043;
hairline wall 76.2 both = known false positive); bump_gate 198 -> 144 FAIL; edge roughness skin/black 0.451 -> 0.472,
black/gold 0.333 -> 0.415 (FAIL), gold/green 0.461 -> 0.534, gold/yellow 0.554 -> 0.523, hairline 0.413 -> 0.414; tiny
islands 57 -> 14. The two worse rows come from fixed beads whose edges now follow sculpted bead creases (122 mm b/g,
130 mm g/green); the 60 px/mm bead sheet shows clean outlines; not proven that the metric misreads creases.
Pause plan (plan_final_r1d.py): STRAIGHT 3 stops, windows 44.78-60.81 / 69.58-85.92 / 91.42-107.66; 52.80 / 77.76 /
104.48 still fit, same swaps (Yellow->Black, Green->White, White->Green). No plan at -45.
Open: brow-tip strand needles < 0.2 mm; crown gold flecks; strand-colour check for gold beads in the green strand; 19
skipped merged pieces keep r1c paint; crown crease; vertical skin line on the green back panel (turnaround back view);
bump_gate crease-aware roughness.
Renders: renders/r1d_hero_front.png, r1d_turnaround.jpg, r1d_face_vs_art.jpg, r1d_beads.jpg, r1d_sides.jpg.
Commit 57ec8d9.

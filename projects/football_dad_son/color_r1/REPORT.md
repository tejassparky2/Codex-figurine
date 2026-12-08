# football_dad_son r1 report (worker Opus high, saved by the coordinator 2026-12-08 ~17:48)

## Result
- 3MF `models/parts_r1/football_dad_son-r1-U1.3mf` (17:43): 1,265,600 faces, 151.5 x 113.4 x 179.0 mm, 1 body,
  turn -15 baked, tilt -45. 4 heads / 5 colours: T1 Orange | T2 White -> Black | T3 Royal Blue -> White | T4 Apricot.
  Pauses 130.36 (126.52-134.20) T2, 144.78 (141.08-148.47) T3. Hand-paint 0 mm2.
- READY `models/print_ready/FootballDadSon-180mm-U1-tilt45-READY.3mf`: tilt_project (-45, support base 2.0, 0.16 mm,
  gyroid 10 %, owner template) + `color_r1/ready_place.py` (+35 mm X, tower (15,140): Orca wipe-tower conflict).
  check_ready PASS: M600 at 130.40 (23 h 12) and 144.80 (25 h 29), all layers 0.16, 29 h 14 min, 363 g,
  2 "potentially lost branch" warnings.

## Pause plan (P1)
- With every art colour: NO plan at any turn x tilt (dad's black watch and boy's white teeth each meet 4 other colours).
  Owner chose the dad's watch ORANGE -> -45 / turn -15, 2 stops (`PLAN.md`, `final_plan.json`).

## Owner circle: dad's beard ("Fix dad upper beard match to photo")
- `s9h_beard.py`: one soul patch from under the lower lip (2.4 mm half-width -> 1.05 mm neck) into the goatee, symmetric,
  old dot absorbed, no moustache; 12.3 mm2 skin -> black, csmooth 0.4.
- `s9i_relief.py`: sculpted beard strands above the goatee sides -> black up to the relief top; 33.3 mm2, csmooth 0.5.
  Render `check6/beard_vs_art2.png`. Coordinator noted thin black wisps along the jaw at +-35 (follow-up asked).

## Mid-round fixes (coordinator T3 review) - all six read fixed (`renders/before_after/`)
dad boots flecks, dad brows, dad right eye lid, boy mouth flecks, watches by shape, ball pentagon edges.
Also: boy sleeve cuff csmooth (`s9g_cuff.py`; forcing faces notched the band), floor-knee white piece -> skin.

## Checks
| Check | Result |
|---|---|
| gate (check5, pre-beard) | spec, readback, hair_edge, fragile (39 features, 0 fail) PASS; autocheck FAIL 3 undeclared (2 real geometry now in `declared_proposed.json`); circles/objects files missing in job root |
| print_gate --declared --slice (check4) | PASS (M600 130.24 / 144.64, wrong-tool paint 1.41 %) |
| verify_3mf (check5) | PASS, watertight, 1 body |
| hair_edge explicit frames | dad OK (wiggle 0.206); boy WARN (wiggle 0.40, 1 sliver, curl outlines) |
| edge sweep (B4) | NOT completed: MemoryError when run in parallel |
| gate on the final beard export | NOT finished (sequential run interrupted) |
| check_ready on READY | PASS |

## Deviations from the art
Dad + boy watches orange; boy boots white (no lime); back boot sole orange, no swoosh; iris 0.58 x opening;
soles 38.7 % flat after a 1.0 mm cut.

## Lessons
- Parallel heavy steps on 15.7 GB RAM: several 1.2 M-face loaders + Orca at once hit MemoryError (print_gate, sweep).
  Run Orca slices in parallel with light steps, not with other full-mesh loaders.
- Orca wipe tower: a 150 mm-footprint tilted model collides with the template tower at x 37: check_ready catches it;
  `ready_place.py` moves both.
- Gate preset slice (18 h 45) vs owner template (29 h 14): quote print times only from the READY slice.

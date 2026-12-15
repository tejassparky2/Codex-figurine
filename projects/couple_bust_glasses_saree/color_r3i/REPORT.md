# couple bust r3i: owner circles on the bride's face (6), the groom's face (3) and her neckline (1)

Renders only (no export, no slice). Owner approved nothing yet. Start: `color_r3h/parts/{groom,bride}.npz`.
Run: `run_r3i.sh` (gates: `gates.sh`). Every change is a designed region of the shared tool
`scripts/beard_outline.py` (spline / polygon in one camera, faces follow the nearest visible sample); specs with
the control points: `tools/i1_bride_face.json`, `i2_bride_neck.json`, `i3_groom.json`, `i4_groom_side.json`.
Probes used to read the clay: `tools/i0_probe.py`. Sheets: `renders/r3i_bride_circles.jpg`,
`renders/r3i_groom_circles.jpg` (r3h | r3i | clay at yaw 0 / -30 / +30 of each spot), made by `tools/i9_circles.py`.

## Rows

| Circle | What was wrong (clay + art) | What was done | mm2 | State |
|---|---|---|---|---|
| 1 her right brow | paint on the sculpted brow but thin, blunt outer end, sharp inner point | one closed outline on the sculpted brow (about 1.2 mm thick, rounded inner end, tapered tail); black outside it in a box back to skin | 2.532 skin->black, 0.317 black->skin | done |
| 2 her right eye, outer corner | sculpted lash spikes only partly black (skin fins between them); white wedge on the lower lid at the corner | solid lash envelope through the spike tips along the whole upper lash; corner wedge white -> skin | 7.581 ->black, 0.648 white->skin | done; from +30 the lash reads heavy (see open) |
| 3 hairline, top right | stepped edge with spurs, skin bits in the hair | one spline: hair side black (1.3 mm band), skin side skin on visible faces only | 4.027 ->black, 1.555 black->skin | done (try 1 failed, see below) |
| 4 her left eye, outer corner | ragged flick, a skin notch at the corner | solid envelope along the whole upper lash to the flick tip | 5.104 ->black | done |
| 5 mouth corner | white ran onto the lower lip at the left end of the teeth | white trimmed to the clay tooth edge, clean taper into the corner | 1.252 white->skin | done |
| 6 jaw / hair | saw teeth (triangles 0.2-1 mm there) and the paint edge 0.5-1 mm off the clay crease | spline on the crease, triangles CUT along it (174 split), hair side black / cheek side skin | 0.489 ->black, 0.380 ->skin | done at the front; my +-30 tiles of this spot are badly framed (not checked there) |
| B7 neckline | the saree's rolled edge band (cloth in the clay) was painted skin from the neck to z 36.5 with purple slivers beside it; a skin streak on a shoulder fold; a thin orange blouse tail below z 55.7 | band and streak -> purple, orange tail -> purple, triangles cut along the band and tail outlines (1,051 split) | 160.133 + 53.830 skin->purple, 13.527 orange->purple | front clean; OPEN from +30 (see open) |
| G1 groom temple | a skin gap between the glasses arm, the hinge and the sideburn above the rim; the sideburn's front edge ragged | gap above the rim -> black (visible faces only, reach 0.15); sideburn front edge = one spline drawn in a yaw-60 side camera, triangles cut (765 split) | 3.906 ->black; edge 0.742 ->black, 1.511 ->skin | done; the strip seen THROUGH the lens is unchanged (see failed) |
| G2 brow over the viewer-right rim | brow stopped at x -7.5 and was ragged; the clay brow runs to about x -5.5 | smooth arc on the sculpted brow, 0.75 mm above the rim (the other brow sits 0.55 mm above its rim) | 4.207 ->black | done |
| G3 moustache left end | skin spur at the mouth corner and a bump into the moustache | one smooth upper-lip line, corner joined to the beard (fill only) | 1.025 ->black | done |

Areas are true surface area of the faces that changed (B7 is larger than its drawn area: steep cloth walls).

## Checks run (final parts)

| Check | Result |
|---|---|
| mesh after the cuts | bride 2,243,932 faces, groom 3,191,894 faces; edges not shared by exactly 2 faces: 0 and 0 (r3h: 0 and 0) |
| `scripts/eye_opening.py bride --check` | PASS both eyes: skin inside 0.0 mm2; her left eye WARN white on the lids 0.613 mm2 (r3h 0.84) |
| `qa/face_gate.py` bride | FAIL, 7 printable of 19 findings (r3g: 5 of 19). hair_wall_rim 2 printable (1.004 + 0.5 mm2 at the circle-3 hairline; r3g 2: 0.274 + 0.281), eye_corner_wedge 2 (R 0.125 NEW, L 0.392; r3g L 0.439), eye_skin_inside r 0.393 NEW, brow_tail 2 (as r3g) |
| `qa/face_gate.py` groom | FAIL, 10 printable of 19 (r3h: 8 of 15). New printable rows: hair_wall_rim 6.834 and 1.982 mm2 on the glasses arm at y 11-16, eye_corner_wedge at 3 places, brow_tail at 2. No face changed label at those places (all groom changes are at y < 5), so I read them as the gate now counting the arm with the hair, because G1 joins the arm to the hair. NOT verified. |
| `clay_check.py` bride | uncoloured 0.391 mm (1 finding; r3g 0.797, 3), spill 2.708 mm (31; r3g 3.879, 35), off-crease 62.825 mm (32; r3g 63.25, 31), flat relief 0 |
| `clay_check.py` groom | uncoloured 0, spill 0.343 mm (2; = r3h), off-crease 16.3 mm (14; r3h 15.25, 13) |
| `selftest_beard_outline.py` | 22/22 |

Not run: export, slice, print gate, fragile gate (renders-only round).

## What failed (kept for the record)

- G1 try 1: painted the skin strip seen through the lens black (rim inner wall guess). Wrong: it is temple skin;
  with reach 0.5 it left a 0.5 mm2 black blot on the temple from yaw 35, with reach 0.15 still specks. Removed.
- Circle 3 try 1: the line sat on the hair step and the skin side used reach 0.5, so the hair step WALL turned
  skin: face_gate hair_wall_rim 2 -> 5 printable (largest 1.386 mm2). Fixed by moving the line 0.3 mm onto the
  forehead and reach 0.05 on the skin side: back to 2 printable, but they are larger than in r3g (1.004 / 0.5 mm2).
- Coarse triangles (jaw, saree, sideburn): painting alone left saw teeth; `cut` added to the tool.

## Open

- B7 from yaw +30 (the groom's side): thin skin / orange streaks remain in the fold next to the groom's kurta.
- Circle 3: 2 printable hair_wall_rim findings (1.004, 0.5 mm2) on the new hairline.
- Circle 2: eye_corner_wedge R 0.125 mm2 and eye_skin_inside r 0.393 mm2 are new gate findings at her right eye.
- A thin skin sliver along the orange sleeve edge at about (26-27, 39-46) hero mm was not circled: not touched.
- Groom moustache top edge: open since r3h, not circled, not touched.

## Owner questions

1. The saree edge band at her neck is plain purple now. The art may show a gold border there: purple or gold?
2. Her upper lashes are one solid black wedge through the spike tips ("no skin fins"). From the side they read
   heavier than before: keep, or thinner?

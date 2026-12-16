# birthday_dad_three_men (Pixar, 3 men: two sons + dad in the centre)
Approved art: approved/three_men_art.png (customer approved; owner "Make this", 2026-12-13).
Base text: "Happy Birthday Dad!" (customer). One piece as Tripo makes it (never split without asking).
Art checklist (2026-12-13): hands - L man R hand on dad's shoulder (fingers shown), L hand in pocket; dad hands clasped
(fingers shown); R man both hands in pockets. No bindi/mole. Hair solid (dad: grey sides, bald top). Clothes plain.
Whole figure in frame. Glasses on the L man (thin rims: fragile-parts check later).
Colours (shelf): Apricot skin, Black (hair, trousers, belts, cardigan, shoes, glasses), Pure White (polos),
Simply Silver grey (R man trousers, dad's hair), brown shoes on the L man (Tan / Rust Copper / Dark Brown: owner picks).
5 colours -> needs a pause plan (brown only at the feet).
Open: height (130/150/180), Tripo sign-in.

## Colour round 1 (2026-12-17), 150 mm (owner: "150mm"), waiting for the owner's OK
Tripo task 6f7ef311-0497-47d8-bc22-5799922eace1 (H3.5 Ultra, 2 M, 70 credits, 220 -> 150). GLB sha1 e27197499df6..., 1,998,438 faces,
watertight, 1 body, 109.0 x 48.0 x 150.0 mm. Soles 34 % on the floor: plane-cut 0.8 mm before export.
Chain (repo root): `partmap.py` (prompts `color_r1/prompts.json`, 348 s) -> `tools/b1_body.py` (colour zones per person) ->
`face_features.py --style pixar` (kept from it: teeth, hairline, sons' rim) -> `tools/f2_design.py f1.npz` (eyes, brows) ->
`tools/f3_apply.py f1 f3` (conforming cut) -> `tools/run_tail.sh` (rim on the nose, brow tails from a 40 deg camera, buckles, edges)
-> `work/final_r1.npz` (4.90 M faces, 0 open edges). Checks by eye: `sheet.py`, `zoom.py`, `rimview.py`.
- Worked: eye opening = sphere fitted to the sculpted eyeball (f2_design); rim = tube round its centre line with depth read off the clay.
- Failed: face_features alone on these faces (catchlight on the wrong side, dad's brows black, rim gap, ragged iris);
  brow tails from the front camera only (forked at 35 deg); rim from the front mask (painted the nose behind it).
- Part map in real use: brown spill 219 mm2 and grey 34 mm2 in the sons' hair, removed by the per-person zones; body edges good.
- Heights at -45 deg: brown 0.1-25.7, white 54.2-113.0 mm -> 1 pause (brown -> white) should work; not planned with pause_plan yet.
- NOT run yet: autocheck, B4 sweep, fragile gate (glasses), pause_plan, soles cut, export, slice.

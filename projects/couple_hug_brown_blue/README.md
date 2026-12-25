# Order 53: hugging couple, brown shirt + blue T-shirt, 150 mm (2026-12-22)
Art from the website order (same file the owner sent in chat): `input/order53_render_owner.png` 1005 x 1566.  NOT approved for a Tripo spend yet.
Art checklist: visible hands 5 fingers; beard edge is loose stubble strands and both hairlines have thin strands = make them SOLID before Tripo; whole figure in frame.
Faces turned to each other: front view only (side views re-pose couples).  One piece, never split without asking.
Colours: skin, black (hair, trousers, his shoes, both watches), brown (shirt), blue (T-shirt), white/cream (buttons, soles, her shoes, eyes) = 5.  Base text is on the website order.

## Model made (2026-12-22 ~20:12; owner: "Yes and also make new orders models")
Picture fixed in ChatGPT (`approved/order53_v1.png`: solid beard, clean hairlines, thick locks; faces and pose unchanged; upscaled 2180 x 3400). Tripo task in `models/tasks.json` (70 cr, 2110 -> 2040, same settings).
`models/order53_v1_tripo.glb` sha1 e9f5035b: 1,976,078 faces, 92.6 x 62.9 x 150 mm, open 0, non-manifold 0, 1 body, soles 92 %. All 4 arms, 4 hands (5 fingers), 4 ears there, also from behind.
INTAKE TURNED IT 90 DEG WRONG (faces look at each other): use `ov.json` {"turn_deg": 0}. Eyes not found by the detector: give them by hand. Her lashes are a comb = smooth to one band. Her sleeve cuff behind is brown in the texture = must be blue.
Spools: Rust Copper or Dark Brown (shirt, compare with the picture), Royal Blue, Black, skin, Pure White / Light Beige (soles, her shoes).

## Coloured, round 1 (2026-12-22 ~21:25, pictures sent, waits for his OK)
Newest mesh `color_r1/work/e6.npz` (palette `color_r1/pal.txt`, spools in JOB.yaml). Chain: tex_cut -> whole parts the texture had wrong (her far ear, neck, back sleeve cuff, white heels, one button) with `spot_fix.py apply --keep 0.002 --pin .25-.7` ->
lash comb -> `lash_membrane.py` -> eye_cut x4 (`eyes_w, eyes_w2, eyes_m1, eyes_m2.json`; irises 2.08-2.33 mm, one dot each) -> brows, moustache corner, brow tails, hair behind his ear -> pieces --merge -> `pics.py`.
Checks: bare_edge, clay_check 8 views, leak_sheet both heads + body, fragile gate PASS (12 thin parts, no slice yet). Not sliced.
PAUSES: 5 colours meet where the shirt buttons are (52-87 mm). With the 5 buttons in SKIN colour 4 heads are enough: tilted -45, 2 stops: start Pure White, Black, Rust Copper, Royal Blue; z 28-48 Pure White -> Apricot; z 72-90 Royal Blue -> Pure White (eyes).
Base text: on the website order.

## Round 2 (2026-12-22 ~21:58, pictures sent, waits for his OK)
Newest mesh `color_r1/work/h3.npz` (e6 -> 9 spots -> crumbs -> hairline chip -> light dot back = e11 -> edge_finish). 0 open edges. In the print plan ALL white between 50 and 90 mm goes to skin colour: 4 buttons in front, the ones behind his fingers (z 61-65) and a hidden white patch under his hand (z 72).
## Print file (2026-12-22 ~22:50, owner OK "make print file")
`ready/w/`: s1 = soles cut 0.6 mm, s2 = back to 150 mm, n = white between 45 and 97 mm in skin colour. `fig.py export --tilt -45`, then
`PART=HugCouple-150mm-U1.3mf scripts/print_chain.sh ready/w models/print_ready/HugCouple-150mm-U1-tilt45-READY-v1.3mf -45 "30.00:1 88.00:3"`. 15 h 35, 2 pauses (layers 187, 550). Upright (`ready/w/up`) was 1 h shorter but supports sat on both faces.
Base for the A1: 105 x 81 x 15 mm, text from the website order (local only).
## Print file v2 (2026-12-23 ~21:40)
`ready/v2/chain.sh` (her blue hem under his shirt, his neck behind the fingers, his eye dots 0.51 mm2) -> `ready/v2/ready.sh`: his Orca settings, both faces blocked for supports. 15 h 25, pauses layer 187 (+3 h 01) Pure White -> Apricot, 550 (+12 h 37) Royal Blue -> Pure White. Strength gate PASS (12 thin parts).

## Print file v3 (2026-12-24 ~18:50): THE file, v2 in `old/`
Owner: "Maks sure all going print files are strong to ship and has no color leaks or uncolored edges and perfectly print ready". `ready/v3/p1.json .. p4.json` drawn with `poly_paint.py` on `ready/v2/a4.npz` -> `c1 .. c4.npz`: both lash ends of the man (torn 0.2-0.3 mm), his outer lash end, black flecks under his nose, crack at the sideburn corner, her two lash ends and the notched dot in her iris (0.61 mm2 repainted for the dot, 0.4 mm2 elsewhere). Clay not moved. 262 face places looked at and answered (`ready/v3/faces.json`).
`ready/v3/ready.sh`: 15 h 24, pauses layer 187 (+3 h 00) Pure White -> Apricot, 550 (+12 h 37) Royal Blue -> Pure White. check_ready PASS, parcel strength 259 g (limit 120), 12 thin parts PASS, 0 patches in the air, colours read back 0.00 mm2 wrong, line check + plate map PASS. 3 "lost branch" support warnings (v2 had 2), none of them starts anything in the air. Not opened in Orca by hand.
- 2026-12-25: PRINTING since 06:21. Skin spool = **Matte Beige** (owner, instead of Apricot; closer to the photo). Power cut at the first swap: layers 299-306 went on without a spool change, white only on supports and ~2 x 2 mm of skin; swapped by hand at layer 306.

PRINTED 2026-12-25 (v4, finished 22:31, 929 min with the stops). Owner's photo: pupils jagged. The four light dots stand 0.06-0.09 mm from the iris edge; irises are only 2.1-2.3 mm. If it is ever printed again: no dots. For this piece: fill the white bite with a fine black pen.

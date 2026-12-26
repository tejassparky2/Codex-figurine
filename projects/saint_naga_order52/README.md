# Order 52: seated saint with seven-headed naga hood, solo, 130 mm (2026-12-22)
Art from the website order (same file the owner sent in chat): `input/order52_render_owner.png` 995 x 1581.  NOT approved for a Tripo spend yet.
Art checklist: hands fused in the lap, 5 each as far as visible; the foot shows 4 toes (add one); the bottom is a round swirl = needs a FLAT seat to stand and glue;
tilak line on the forehead: remove from the art, paint flat after; face only ~14 mm wide at 130 mm (eyes ~3 mm); small cloth lumps at the left calf: smooth.
Colours: gold (hood, neck snake), black (hair, beard), skin, red (garland), brown (rudraksha), orange (dhoti), white (eyes) = 7 -> pause plan needed.

## Model made (2026-12-22 ~20:10; owner: "Yes and also make new orders models")
Picture fixed in ChatGPT (`approved/order52_v1.png`: forehead line removed, 5 toes, flat seat, solid hair; upscaled 2140 x 3400). Tripo task in `models/tasks.json` (70 cr, 2180 -> 2110, H3.5 HD Ultra 4K, 2 M).
`models/order52_v1_tripo.glb` sha1 79475ae5: 1,990,790 faces, 91.7 x 57.6 x 130 mm, open 0, non-manifold 0, 1 body, seat 81 % on the floor (needs none or a tiny cut). Hands 5 + 5, foot 5 toes, both ears, back clean (`intake/look8.jpg`, `close.jpg`).
Tilak line: PAINT flat on the forehead (customer picture `input/`). Watch: raised cobra head at his left cheek stands on a thin neck = fragile check. Colours 7: at shoulder height black, gold, skin, red, brown meet = 5 for 4 heads: plan before colouring (beads black, or ask).
Spools on the shelf: Orange, Red, Dark Brown, Silk Gold, Black, Apricot / Matte Beige, Pure White.

## Coloured, round 1 (2026-12-22 ~21:15, pictures sent, waits for his OK)
Newest mesh `color_r1/work/b7.npz` (palette `color_r1/pal.txt`, spools in JOB.yaml). Chain: tex_cut (17 s) -> spot_fix rounds s1-s11 -> eye_cut (`eyes.json`: irises 1.50 mm, lash 0.42) -> tilak.py (gold, flat, 5 mm2) -> pieces --merge.
Checks: bare_edge top 16 looked at one by one (real: bead end under the snake, half a bead, 2 beads behind the raised snake, a chip at the toes = fixed; the rest clean), clay_check 8 views, leak_sheet, fragile gate PASS (10 thin parts, no slice yet). Not sliced.
PAUSES, upright (tilted -45 has 5+ colours from 40 to 62 mm = no plan). Heights: orange 0-38, red 32-78, brown 39-80, gold 59-130, black 71-107, white 90-91, skin 2-100.
  A (beads stay brown, 3 stops): start Apricot, Orange, Red, Silk Gold; z 38.5 Orange -> Dark Brown; z ~71 Dark Brown -> Black (78 mm2 of beads above, 17 of it in front, print black); z 78-89 Red -> Pure White.   B (all beads black, 2 stops): start Apricot, Orange, Red, Black; z 43-59 Orange -> Silk Gold; z 78-89 Red -> Pure White.
NEXT after OK: supports under the seven cobra heads land above his hair and face: slice, look, block the face. Small base (no text on the order).

## Round 2 (2026-12-22 ~21:58, pictures sent, waits for his OK)
Newest mesh `color_r1/work/h2.npz` (b7 -> 2 spots -> b8 -> edge_finish). 0 open edges. Pause heights as in round 1 (edges moved 0.1 mm).
## Print file (2026-12-22 ~22:50, owner OK "make print file")
`ready/w/`: s1b = bottom cut 1.2 mm, s2 = back to 130 mm, n = beads above z 69.28 black, bottom cap orange. Export: `export_paint.py n.npz part.3mf --palette "#E6BAA8,#F07A1E,#BB1D11,#EFC13A" --to-slot 0,1,2,3,2,1,1 --no-gate`; then
`PART=Saint-130mm-U1.3mf scripts/print_chain.sh ready/w models/print_ready/Saint-130mm-U1-upright-READY-v1.3mf 0 "37.52:2 69.42:2 77.60:3"`. 11 h 57, 3 pauses (layers 235, 434, 485). Checks and grams: SESSION_LOG.
NO BASE (owner 2026-12-22 "Saints no base"): the plain one is in print_ready/old.
## Print file v2 (2026-12-23 ~21:40)
Same paint as v1. `ready/v2/ready.sh`: his Orca settings (first layer 0.20), support blocker on the face. 11 h 54, pauses layer 234 (+3 h 28) Orange -> Dark Brown, 434 (+7 h 03) Dark Brown -> Black, 485 (+8 h 10) Red -> Pure White. Strength gate PASS (13 thin parts).
## Print file v3 (2026-12-24 ~18:50): THE file, v2 in `old/`
`ready/v3/p1.json` on `ready/w/n.npz` -> `n1.npz`: black tails past both outer eye corners off, hairline over the tilak smoothed, skin fleck in the hair filled (0.2 mm2 in all). Clay not moved. 120 face places looked at and answered (`ready/v3/face3.json`).
`ready/v3/ready.sh`: 11 h 54, pauses layer 234 (+3 h 28) Orange -> Dark Brown, 434 (+7 h 03) Dark Brown -> Black, 485 (+8 h 11) Red -> Pure White; gold = Silk Molten Gold. check_ready PASS, parcel strength 1934 g, 13 thin parts PASS, 0 patches in the air, colours 0.78 mm2 off (the bead where brown changes to black at the stop). Not opened in Orca by hand.
## Print file v4 (2026-12-26 ~14:08): THE file, v3 in `old/`; first swap as late as it can be
Owner: "I am going out until 5:30 so i want no swaps until then", "make sainth pause comes as later it can then give me file let me start". Same mesh and paint as v3, only the heads changed (`ready/v4/ready.sh`): Dark Brown sits in the gold's head from the start (gold is first needed at layer 365), so Orange -> Silk Molten Gold comes at layer 364 instead of Orange -> Dark Brown at 234.
11 h 55; start Apricot, Orange, Red (Snapmaker), Dark Brown; layer 364 (+5 h 37) Orange -> Silk Molten Gold, 434 (+7 h 03) Dark Brown -> Black, 485 (+8 h 11) Red -> Pure White. check_ready PASS (`--late`, his clock time), line check PASS, 0 patches in the air, colours read back as v3.
Trick for later orders: a colour that starts late may share its head with one that ends before it; look at every head's first and last layer before saying "the first swap cannot come later". First try failed: --to-slot follows the label order of JOB.yaml (skin, black, white, gold, red, brown, orange), not the order in the notes.

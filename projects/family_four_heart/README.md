# family_four_heart (Pixar, family of 4: boy with blue glasses, dad, mom with bag, girl)
Approved art: approved/family_four_art.jpg (customer approved; owner "Make this", 2026-12-13).
Base: a heart symbol (customer); text not given. One piece as Tripo makes it.
Art checklist (2026-12-13): boy R hand down (small), dad arm round the boy (fingers), mom hand on the girl's head,
girl both hands on the bag. Small gold hoop earrings (mom), thin black wristband (boy), thin bag strap (fragile),
blue glasses (boy, fragile). Hair solid. Whole figure in frame.
Colours in the art (~10): skin, black hair, mom/girl dark-brown hair, dark-brown polo, white shorts/tee/sneakers,
orange tee, royal-blue glasses, black top, red shorts, beige bag, light-blue denim shorts, grey shoes/crocs, pink crocs,
gold earrings. Far over 4 heads: needs merges (owner OK) and/or pauses; plan at intake.
Open: height (130/150/180), Tripo sign-in, base text (heart only?).

## Model (2026-12-17, owner: "urgent order remove base as we will be doing it seperate and make model")
The sent art = the approved art with our base pasted under it, so the base-free original was used (local upscale, `art/tripo_input.png`).
Tripo 53b70b51-5cac-4924-ae0a-71828875690f (H3.5 Ultra, 2 M, 4K, remove lighting, 70 credits, 150 -> 80). GLB sha1 8ac44a96...,
1,960,658 faces, watertight, 1 body, 111.0 x 58.1 x 150.0 mm (150 mm: owner 2026-12-17). Soles 72 % on the floor (0.1 mm cut).
Looked at 4 sides, 4 heads at 0/+-35, hands, shoes (`color_r1/tools/look0.py`): no fault found; a free Tripo retry is still there.
Plan (`color_r1/tools/p0_plan.py`, rough texture labels, NOT pause_plan): one piece has 7 colours at one height (48-66 mm upright,
36-60 mm at -45), so no 4-head plan with the art's colours. Per person: 4 or fewer at every height, 1-2 changes each (estimate).
Owner decides: split by person, or one piece in skin / white / black / orange (polo black, shorts orange, bag white).
No spool: hot pink (Pink is pale), dark grey (Simply Silver). Mom's and girl's hair: black or Dark Brown.

## Colour round 1 (2026-12-17, 150 mm, full art colours, waiting for the owner's OK)
- Body: `scripts/auto/partmap.py` (color_r1/prompts.json) -> `tools/b1_body.py` (each colour only in its garment's zone; Tripo's red shoe lining, yellow
  clog stripe and salmon sole removed) -> `work/b1.npz`.
- Faces and edges: `cd color_r1/tools; bash run_tail.sh` (about 2 min): `f2_design.py` (eyes on the clay eyeball, brows on the clay pad, rim) ->
  `f3_apply.py` -> `h1_details.py` (hoops beige by clay thickness, islands) -> `clay_snap.py` -> `g1_strap.py` (strap edge from the clay height,
  skin slivers closed) -> `edge_cut.py` -> `work/final_r1.npz` (1,988,360 faces, 0 open edges). Pictures: `hero.sh` (ONE studio4 call = 4 sides).
- Read on the clay because the texture was wrong: rim corner at the nose (skin in the texture), girl's far eye opening and near brow, strap edge (0.7 mm off).
- Differs from the art: polo Dark Brown (art olive brown), clogs Pink (art hot pink), boy's yellow clog stripe left white, hoops and buckle in the bag's beige (art gold), hair black.
- Not done: autocheck / colour_cleanup / gate, fragile check, soles, pause plan. Split by person or one piece: owner has not answered.

## Colour round 2 (2026-12-17), owner on r1: "There are uncolored hair edges and colors leaks"
Run from `color_r1/tools`: `run_tail.sh` (f2 -> f3 -> h1 -> clay_snap -> g1_strap -> **k1_hair_brows -> k2_fix -> edge_all** -> h1), then
`cp ../work/h4.npz ../work/final_r2.npz`, `hero.sh r2`, `sheet.py .. faces`.
- clay_check r1 -> r2: uncoloured 12.8 -> 4.3 mm2, spill 23.5 -> 11.9 mm2, edges off the crease 94.5 -> 12.9 mm. Still HOLD by its
  rule; the biggest left is a 2.3 mm edge and 1.5 mm2. Watertight, 0 open, 0 non-manifold. wrong_colour was not re-run on the final file.
- Worked: hair fold, 8 brows, fringe notches, glasses arm, fingertips and strap TRACED as polygons on the clay (`gridzoom.py` gives a 1 mm
  grid, PAINT=1 shows the paint) and cut with a conforming cut; brow side walls grown where the clay is steep (> 24 deg) against the
  skin round it; `edge_all.py` (crease pins off) for the saw teeth; `sweep.py` (heads, 8 views) + `body.py` (body, 8 views).
- Failed: face_features `--parts wall` painted 1-2 mm of forehead black on all four; clay_snap skin:black changed 0 faces; automatic
  brow outline (texture + top-hat) spilled under the brow; wall growth without a distance cap made a black bridge brow -> fringe.
- Render: white shorts looked orange/red from light bouncing off the shirts. `HERO_BOUNCE=0` (studio4.py) removes it; now the default in hero.sh.
- WAITING: owner's OK on r2; split by person or one piece (4 colours). No print file before both.

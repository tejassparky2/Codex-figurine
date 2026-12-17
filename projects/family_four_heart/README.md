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

## Print files: 4 pieces + heart base (2026-12-17, owner "family of 4 colours ok, split by person are minimalist possible")
Numbers: `models/print_ready/PRINT_NOTES.txt`. Scripts in `ready/` (repo root). 4 is the minimum: every group of 2+ people needs >= 5 colours at one
height at every turn x tilt (`s2_groups.py`), so no pair can stay joined with the approved colours.
Order: `s1_person.py` (person map, graph cut on colour edges and creases) -> `fig.py soles --cut 0.6` -> `fig.py parts --person` ->
`scripts/joint_smooth.py` (mom | girl) -> `s3_joints.py` (0.12 mm glue room) -> `s4_own.py` (own colours, glue faces = colour around) ->
boy: `deepen_frame.py --label 6 --seed -38 -19.2 92 --box -51 -23 -22 -10 82.5 96.5 --max-thick 2.5 --clear -0.35 --depth 1.9 --depth-level 5` ->
`s6_glasses.py` -> `r1_ready.sh NAME Name` -> `check_ready_parts.py` (sole / pocket / balance / final meshes) -> `fit.sh`, `path.py`.
- Worked: cuts on hems, hairlines and the armhole: dad's hand prints with the boy, mom's arm + dad's hand with the girl; no seam on bare skin or cloth.
- Failed: plain membrane at the hug (mom | girl): it folded through itself in the armpit, 5.7 mm3 overlap, 15.1 after glue room. Carving one part by
  the other (`s3_joints.py --carve`) did not help (the fold is inside one part). `scripts/joint_smooth.py` (level set of a harmonic field between the
  two skins) fixed it: 0.13 mm3, slides free.
- Failed: glasses arm thickened to 1.65 mm showed a blue nub in the lens from the front: its inner part is painted skin.
- Glasses: rims 0.98 -> 1.95 mm deep (level stretches to the face), arms 1.2 -> 2.0 mm2; gate 55/59 % joined, 0.7 mm2 -> 100 % joined.
- basekit: `text: []` + `heart: true` now gives a plaque with one centred heart (was: plain base, heart silently dropped).

## v2 print files (2026-12-17 night): leaks, hidden joints, strength. Waiting for the owner's OK
Order: `leak/f_{boy,dad,mom,girl}.py` -> `leak/back.py` (boy rims, mom strap) -> `leak/hem.py` (dad's sleeve end) -> `leak/jit.py` -> `leak/mark.py` -> `ready/parts4/` ->
`ready/fit.sh` -> `ready/r2_ready.sh NAME Nice` -> `fragile_gate.py --gcode-dir` -> `ready/readback.py` -> `studio_white.py` (HERO_BOUNCE=0) + `leak/white.py`.
- Worked: `capfill` (glue faces take the part's own colour walked over the mesh from the rim): no coloured line from the front even with a 0.3 mm joint.
- Worked: `hem.py`: the cut had left a ragged bite (2 x 2 mm) in dad's sleeve in open front view. A smooth slab joined to dad, the same slab + 0.12 mm taken out of mom.
  Only the white studio render showed it; the leak sheet per part could not (it needs the glued pair). Look at joints on the GLUED model.
- Worked: `back.py` thickens thin parts from behind within their own front outline: boy rims 1.2 -> 2.0-2.3 mm2, mom's strap 0.53 -> 2.0 mm2.
- Failed: capfill by nearest point (mixed colours on the bag); strap backing with a join (lumpy from the side); `weld_safe` refused mom (2 plate-degenerate
  triangles from the boolean) -> `jit.py` (corners < 3 um pushed 6 um apart) fixed it in 4 passes; glue_fit said FAIL 0.855 mm until the new hem's hidden faces
  were marked as glue (`mark.py`): false alarm, the real gap is 0.02-0.12 mm.
- White shorts still catch a little orange/red bounce in the render (studio_white.py has no HERO_BOUNCE switch): light, not paint (read back: 0 wrong triangles).

## v3 eyes (2026-12-17 ~23:45): "Family of 4 need little work on lashesh and girl iries", "Men lashesh good for boy". Waiting for the owner's OK
`PYTHONPATH=eyes python eyes/{boy,girl,mom}.py` (from this folder; input `ready/parts4`, output `eyes/*_a.npz`) -> `ready/parts5/` (dad copied unchanged) -> `eyes/ba.py` = before/now picture.
- Boy: sculpted lash spikes flattened (max about 0.8 mm patches), smooth men's lash like dad's. Girl: round irises, one clean white wedge, black only on the lash. Mom: black only on the spikes; irises unchanged.
- Checked: 0 open / 0 non-manifold edges; faces more than 7 mm from the eyes identical in shape, colour areas equal (boy, mom, girl). NOT done: slice, gate, fragile check, print files (after his OK; dad's v2 file stays valid).
- Worked: eyeball triangles are too coarse for a thin white wedge: cut a 0.13 mm grid into the eyeball first, then the design lines.
- Failed: closing the lash outline through the iris (flat-bottomed eye: close it well below the ball); lash edge from "stands proud of the skin" on mom's right and girl's right eye (fills the gaps between spikes: mom's kept as it was, girl's drawn by hand); Mesh.smooth on the lash edge (> 2 min, stopped).
- Round 2 (owner: "Do same men simple eye lashesh for both girls and fix that skin patch on brows and cut that extra sculpted clay of lashesh"): `eyes/{girl,mom}_men.py 1` after girl.py / mom.py -> `eyes/*_b.npz` -> `ready/parts5`.
  `eyes/men.py` = the reusable tool: flatten the spikes outside a smooth lash line, iron the band (25 steps), repaint. Moves up to 0.85 mm. `eyes/brow_{g,m}.py` = brow outlines traced on the clay edge.
  Checked: 0 open / non-manifold; shape and colours more than 7 mm from eyes + brows unchanged. A few folded triangles (about 15 pairs on mom) in the flattened skin: look for them in the slicer check. Not sliced yet.
- LESSON: printed Pixar figures: use the simple smooth lash for women too, unless he asks for spikes.
- Round 3 (owner: "Boy iris not looks round and mother eyebrows should be uniform and same on both eyes"): `eyes/boy_iris.py` -> `boy_b.npz`, `eyes/mom_brow.py` -> `mom_c.npz` -> `ready/parts5` (round 2 kept in `ready/parts5_r2`); picture `eyes/ba3.py`.
  - Iris = one true circle in the front view (L r 2.33, R r 2.15); black that stuck out beside it goes back to skin; black is only allowed within 0.14 mm of the old eye, else it lands on the socket wall (seen from the side).
  - Brows: measure both in the head frame (yaw 8, roll -4.6 deg), average into ONE mirrored outline, flatten the old clay to skin (least bending), raise the same smooth 0.5 mm pad on both sides. Old pads were 0.7-1.0 mm with hair grooves.
  - Worked: cut the patch out as its own small mesh, work there, put it back by exact rim vertices: 26 s instead of > 2 min. Failed: cutting the outline before flattening (ragged edge); cutting rim edges (188 open edges).
  - Checked: 0 open / non-manifold, unchanged outside the edit zones. NOT done: slice, gate, fragile, print files.
- Round 4 (owner circled, no words: boy's right eye white + the lump in that lens, both of mom's eye whites): `eyes/wedge.py` (mom_c -> mom_d, boy_b -> boy_c), then `eyes/lump.py boy_c boy_d` -> `ready/parts5` (round 3 kept in `ready/parts5_r3`); picture `eyes/ba4.py`.
  - The white had a blunt, notched top end. Now a crescent: one lash curve meets the iris circle in one sharp tip. Mom's irises are true circles too (r 2.58 / 2.42); her white dots r .78 -> .67 because the right one nearly touched the white (0.12 mm of black left).
  - The lump was OUR OWN hidden strength join (`ready/s6_glasses.py`, glasses arm to temple): its front end stood inside the lens opening. Cut back to the old skin (`ready/g1.npz`) only where it shows + 0.1 mm behind the rim. Join left: 3.05 mm2 (was 4.94; 1.95 before we added any). Check it in the fragile gate.
  - Failed: cutting 0.25 mm behind the rim and deep (join fell to 2.18 mm2); painting the join's underside blue (wobbly arm edge from the side); reading the curve points off a scaled picture (one eye drawn 0.7 mm too narrow: read the grid numbers).
  - LESSON: after every hidden join / rib, look THROUGH lenses and openings from the front, not only at the outline.
  - Checked: 0 open / non-manifold, everything 7 mm or more away unchanged, yaw +25 / -40. NOT done: slice, gate, fragile, print files.
- Round 5 (owner circled the bare strip under the boy's picture-right brow: "Not checking uncolored edges correctly you and tool also?"): round 4 kept in `ready/parts5_r4`, new set in `ready/parts5`; picture `eyes/before_now_faces5.jpg` (`eyes/ba5.py`).
  - WHY missed: I looked only at the circled spots; `clay_check.py` knows raised shapes only if narrower than 1.4 mm (a brow is 2.1 mm) and skips walls steeper than 60 deg: 0.0 mm2 at his circle. NEW `scripts/qa/bare_edge.py` walks over the clay from every paint edge to the next fold: 1.09 mm2 at his circle before, 0 now.
  - Chain: `bash eyes/be.sh NAME ZONE SUFFIX --bare --fix OUT --fix-pairs 0:1` (girl: `--fix-only 8,9,11,13`) -> boy `eyes/boy_brow.py`, dad `eyes/dad_brow.py` -> `eyes/retouch.py IN OUT rt_{dad,mom,mom2,girl}.json` (small areas traced in one view).
  - Found besides his circle: bare back / tail of both of dad's brows (9.9 mm2), a black blob on mom's temple (0.82 mm2), her brow tail tip, the boy's other brow tail, hair edges on the girl (1.9 mm2).
  - Failed: one fitted curve past the ends of a strip (spikes); repainting the girl's back (it is the hidden glue side: left as it was).
  - The tool still says HOLD on all four (boy 9, dad 8, mom 3, girl 12 findings). Looked at on the sheets: joins of glasses and skin, folds inside hair, lash / lid edges drawn on purpose, strips under about 0.3 mm. Its "black on skin clay" class is often false.
  - The tool did NOT report the blob on mom's temple (an island, not an edge): also list small colour islands. I found it by eye.
  - Checked: 0 open / non-manifold, volume unchanged (boy +0.02 mm3), 8.2 / 9.9 / 4.6 / 1.9 mm2 recoloured. NOT done: slice, gate, fragile, print files. Dad's v2 print file is now old too.

## 2026-12-18: round 5 approved, print files v3
Owner: "Colors ok make print file of family of 4". `ready/r3_ready.sh NAME Nice` (parts5 -> w3_NAME -> READY-v3). All four: verify_3mf PASS, check_ready PASS (6 pauses, all 0.16 mm),
fragile gate on the real slices PASS (0 of 15 / 10 / 10 / 8 thin features failing), paint read back with the pauses: 0 wrong triangles (`ready/readback3.py`), glue_fit PASS. Sent. v2 files renamed HOLD.

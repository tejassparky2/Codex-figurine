# Scarf lady + Labrador (semi-realistic, art stage)

Owner 2026-12-19: "Make this in printable colors and make it printable simplified scarf", "Use chatgpt also fix that palm position", "The palm should be other side as arm proportion".

Art made in ChatGPT (owner's account, Chrome), one chat:
- v1 (renders/chatgpt_v1.png): flat colours + 5-band scarf + hand, but turned cartoon (face and dog changed): rejected by me.
- v2: "start from my ORIGINAL ... keep the semi-realistic style, her real face": likeness back. Hand still palm down.
- v3 (renders/chatgpt_v3.png): only the hand changed, palm up, biscuit across the fingers, thumb on top. Sent to the owner.
- v4 (renders/gemini_v4.png, Gemini on the tejasnnnp account): owner "No pam should be other side use gemini": her LEFT hand with the palm to the camera, thumb on top. Sent.
- v6 (renders/composite_v6.png): owner "Her head seems compressed?": Gemini v5 restored the face width from the original (and wrongly the old scarf); v6 = v5 head composited on v4. Sent.
- v7 (renders/composite_v7.png): owner sent a reference with MUFFIN on the harness + "Make 3d model use all our latest things". Gemini added the plate but also brought back knit + striped scarf, so only the harness area (1480-1960 x 750-1230 px) was pasted onto v6.
- Views (multiview recipe): Gemini 2x2 sheet (gemini_4views_v1.png) broke the side views (dog turned away, left view not turned); second ask with the camera spelled out per side (gemini_sides_v2.png) held the pose: from the dog's back + from her back. ChatGPT flatten skipped: Gemini output already flat.
- Open before Tripo: owner OK on the set, size (130/150/180/200), spend (~55 cr multiview / ~40 single).

Spools (measured CIEDE2000 from the owner's art to docs/filament_seed.json):
| Part | Art | Spool | dE |
|---|---|---|---|
| skin | warm | Apricot #E6BAA8 | (lit sample; standard skin) |
| hair, trousers, harness, dog nose | #2F2A27 / #3D3938 / #242128 | Black #0E0E10 | 9 / 14 / 7 |
| sweater + scarf blue | teal #215D76 | Royal Blue #01387B | 16 (no teal spool on the shelf) |
| scarf yellow, biscuit | #FDC02F / #FECA61 | Yellow #FFCC33 | 4 / 5 |
| scarf grey | #8B9193 | Simply Silver #8C979D | 3 |
| dog, cup, shoes | #F4CFA1 / #F2D5B3 / #FDE0C2 | Light Beige #D7CAAB | 8 / 7 / 9 |
| eye whites, teeth | | Pure White | |
| dog tongue | #B3665A | Pink #F1B3C0 | |
Base in the art = black disc; our base is made separately (A1), smallest.
Next: owner approves the art (and the Tripo spend) -> Gemini side/back views (pose holds) -> ChatGPT flat -> Tripo.

## Tripo (2026-12-19, owner "Go on", "150mm")
Studio HD Model, single image approved/scarf_lady_muffin_v7.png (the 3/4 side views were not fed to Tripo: Studio multi-view wants orthographic sides), Ultra, 4K, Remove Lighting, PBR, 2 M polycount. 70 credits (2190 -> 2120). Task 7ad6fa04-2e84-4fba-b089-7a307fe4590d (models/tasks.json), ~4 min.
Intake: 1,962,302 faces, 162.7 x 122.4 x 150.0 mm (150 includes Tripo's thin oval base), open edges 0, non-manifold 0, 1 body, soles 100 % on the floor. MUFFIN letters and scarf bands are sculpted (raised / grooved). Intake found 1 head (dog not counted) and no eyes for person1: overrides needed before the face step.
Open: keep Tripo's base as the plinth or cut it and make our smallest A1 base (owner).

## Colour round 1 (2026-12-19 evening, owner "start coloring")
`scripts/quick_start.py scarf_lady_labrador --from couple`, then in color_r1: partmap (8 labels, 329 s GPU) -> `tools/b1_body.py` (grey scarf bands from the texture, pink only in the dog mouth, biscuit top yellow) ->
`heads.py to her` + `tools/f_semi.py her` (NEW, semi-real face in its own frame: eyes = black almond over the opening + lash rows, teeth traced on the 1 mm grid, brows = designed tapered arcs; the texture brows were blobs) ->
`tools/c_job.py` (dog eyes = dark texture round each eyeball + holes filled; whole nose leather black by depth y < -51.8; white only on MUFFIN / teeth; pink only with pink texture; skin on the dog -> cream; islands < 1.2 mm2) ->
`clay_snap.py --reach .8 --skeleton .6` -> `tools/edge_all.py` -> work/h4.npz (2.12 M faces). Leak sheets (her, dog, body) looked at: no leaks found. Pictures renders/r1.
Failed on the way: dog eye by sphere fit (fitted the pupil only, r 0.8); nose dome by sphere shell (painted a ring on the muzzle); right-eye trace read off the wrong grid origin (0.5 mm high: slivers on the lid).
OPEN (owner): 8 colours at one height (60-110 mm: skin, black, white, blue, yellow, grey, cream, pink); 4 heads cannot print it. Merge plan needed before the print file.

## Colour round 2 (2026-12-19, owner: "fix full where is eyes so many leaks and uncolored edges")
Chain from h4 (round-1 chain with the new f_semi eye block):
`beard_outline.py h4 tools/r2_hairline.json h5` -> `r2_earlock.json h6` -> `r2_pearl.json h7` -> `tools/islands.py h7 h9` (islands < 1.2 mm2 take the neighbours' colour).
- Eyes (f_semi.py, round-1 copy in f_semi_r1.py): opening = loose polygon & depth (y - gauss .6 mm > .03), lids = quadratic fits,
  iris .225 x width clipped by the lids, lash band from the lid fit to the CLAY outer corner (weighted corner point), reset ring 1.6 mm.
  Eye regions need a 2.5 mm depth gate (eyeball sits ~1.5 mm behind the lash beads); box depth y < 9 (turned head).
- Hairline: left line 2 mm offset (wisps -> hair, cut along the line); right temple line kept ON the old hair edge (a line 1.5 mm
  inside painted a black blob on the forehead) and ended at z 11.6 (below it there is no hair clay).
- Ear lock: needs `cut: true` (without it the coarse triangles gave a saw edge). Pearl stud white (r .58 at (-12.31,-3.58)).
- bare_edge.py her zone: 61 findings / 47.7 mm2 -> applying its `to` labels (not protect) -> 34 / 19.4 mm2; remaining are eye
  corners inside the protect mask (designed eyes, by intent) and sub-mm slivers.
- Leak sheets her + dog clean. Pictures renders/r2/. Still OPEN: colour count vs 4 heads, base (Tripo oval or A1 base).

## Round 3 (2026-12-19 ~23:20, IN PROGRESS; account limit 95 %: next account continues HERE)
Owner after round 2: "Please use our latest tools and everything is am ok with spilt dog and Please make her eyes eyebrows everything
follow sculpt".  So: (1) every face feature = a piece of the CLAY relief, not a drawn shape; (2) the dog may be SPLIT off (his OK);
(3) latest shared tools (SCRIPT_REGISTRY rows 37/44/46/118/120/125/130/131/133).
Base question still unanswered (keep Tripo oval base or cut it + A1 base): ASK with the round-3 pictures.
Done so far (color_r1/tools):
- `relief.py OUT x,z,half,sigma,range`: local relief map (depth minus gaussian), blue proud / red recessed, 0.5 mm grid. sigma .5 shows
  lash bead ridge + eye recess; sigma .3 shows the brow pads (left pad x -3.0..3.0, z 5.05..6.0; right = smooth band above the crease).
- `s_masks.py OUT.npz OUT.jpg`: sculpt masks in her frame (PPM 120, window x -4..12, z -1..9): lash = proud (rel .5 < 0) inside loose
  zone, white = recessed (rel .5 > 0) between lash and lower lid, iris = circle .225 x eye width clipped by white, brow = proud (rel .3 < 0)
  inside zone.  Run 1: L eye W 5.03 (lash 2.82, white 3.77, iris 2.09, brow 7.46 mm2), R eye W 3.01 (lash 1.70, white 1.84, iris 1.01,
  brow 1.82).  Look at work/look/s_masks.jpg (relief grey + outlines: red lash, green white, magenta iris, blue brow, yellow zones).
NEXT:
1. Check s_masks.jpg: no edge may follow a yellow zone line (that is drawn, not sculpt); widen the zone where it does.
2. Paint: in f_semi.py replace the r2 eye block + brow strokes with these masks (sample s_masks.npz with the same samp()/split() code;
   depth gate 2.5 mm for eye regions, reset ring first), chain h1.. as in round 2 (README above) -> h9.  Keep hairline / ear lock /
   pearl specs (r2_*.json) and tools/islands.py.
3. clay_snap.py --reach .9 --skeleton .7 + edge_cut on the face zone; bare_edge.py her zone; leak_sheet her + dog.
4. Lips / teeth: check they sit on the sculpted lip line (relief.py at the mouth, ~(4,-5)); fix the same way.
5. SPLIT DOG: family-of-6 way (memory split-family6-way): seam behind, shown to owner first; glue_ready.py + joint_path + joint_exact
   PASS; ready_checks --glue-with.  Dog then has its own colours (cream, black, white, pink, yellow MUFFIN, grey harness?) and she keeps
   hers -> recount heads per part with pause_plan at the tilt.
6. quick_render lit pictures renders/r3/ (4 sides, face 3 views, eyes, dog, split seams) -> send, ask base question. No print file
   before his OK.
Mask check (s_masks.jpg, run 2): EYES OK: left lash = bead ridge from x -3.4 to 2.3, white = recess down to the lower lid; right
eye the same. BROWS NOT YET: left brow top edge follows the relief, but its bottom edge and both ends sit ON the yellow zone (drawn):
lower the zone bottom to ~4.7 and push the ends out to -3.9 / 3.9 so the relief decides; right brow: top edge follows relief, the
LOWER edge follows the zone: move the zone's lower side down to the crease (~0.3 mm) and recheck. Lash edge scallops ~0.1 mm (below
print resolution; smoothing .07 already on).
Round 3 face DONE (2026-12-20 ~00:15): `bash tools/run_r3.sh` (s_masks -> SCULPT=1 f_semi -> back -> c_job -> clay_snap -> edge_all ->
r2 hairline/earlock/pearl -> islands = k9) -> bare_edge --faces -> `tools/bare_apply.py` (skips protect) -> islands = **work/k11.npz**.
Brows: opening .35 mm + smooth .14 (first run had a notched outer end + jagged top). bare_edge 48.2 -> 21.9 mm2 (rest = eye corners in
protect + slivers). Pictures renders/r3/r3_face.jpg, r3_4sides.jpg sent. NEXT = dog split (step 5), base question.

## Split (2026-12-20 ~01:00): dog split approved by the owner; base = A1 by our rules (bases on A1, smallest, text from the website)
- `fig.py soles JOB.yaml color_r1/work/k11.npz split/s1.npz --cut 10.3 --max-cut 11` removes Tripo's oval base (base top z 9.72):
  8 flat glue loops, 3619.5 mm2, contact 92 %, watertight.  Then x1.0737 so the figure is 150.0 mm tall (163.4 x 116.2 footprint) = split/s2.npz.
- Lady and dog touch ONLY at the biscuit / tongue (x 19-31, z 82-87 before scaling). person map split/person.npy (box faces: cream/pink -> dog,
  skin/yellow -> lady), `fig.py parts JOB.yaml split/s2.npz split/parts --person split/person.npy --names lady,dog`:
  lady 1.24 M faces / dog 0.64 M, both 1 body 0 open edges, joint 93 mm2 (biscuit stays in her hand), soles 83.8 % / 95.7 %.
- Checks: glue_fit (at rest) PASS on the plain split; joint_path PASS (needs `--max-gb 0.5` while Orca is open: free RAM ~3 GB; glue_ready.py has
  no --max-gb and stops) 14 free ways, best out (-12, 72); joint_exact --play .1 FAIL: 0.09 mm sliver bite.  joint_relief --clear .1 --up .1
  -> split/parts/dog_t.npz: exact still prints FAIL on the +w side (0.031 vs 0.03 mm, 0.013 mm3), path PASS, glue_fit FAILS "caps do not meet"
  (p95 0.86 mm: the lip over the biscuit is trimmed along the slide).  Looks: split/mouth_options.jpg (top plain, bottom relieved): almost the
  same, hairline gap under the upper lip from the side.  CHOSEN: dog_t, the mouth is a resting contact, NOT a glue joint; both glue to the base.
- OPEN: (1) assembly order with the base: dog's way out goes 12 deg DOWN, so: dog on the base first, then the lady slides in from her left-back
  (check a horizontal way with joint_path before promising); (2) A1 base (scripts/round_base.py style, smallest, text from the website order;
  pocket only for the dog, flat glue area for the lady); (3) colours per part + pause plan at the tilt (lady: skin, black, white, blue, yellow,
  grey, cream mug/shoes...; dog: cream, black, white, pink, yellow MUFFIN?) -> ask owner only if > 4 heads + pauses fail; (4) fragile check after
  his OK; (5) pictures of the split (seams) to the owner BEFORE any print file.
- BASE (2026-12-20 ~01:30): website order 50 ("Couple figurine, 15 cm", the only order with no job) text "Happy Birthday Mama, missing the rusk ❤️"
  (rusk = the biscuit) -> JOB.yaml base text + heart true. `fig.py base JOB.yaml base --figure split/parts/lady.npz split/parts/dog_t.npz --render
  --name ScarfLady-base`: 185 x 134.2 x 15 mm, pocket 1.0 mm, plaque 164.7 x 13.9, text 143.7 x 7.5 mm, stroke 0.8.
  `a1_base_project.py base/ScarfLady-base-U1.3mf base/ScarfLady-Base-HappyBirthdayMama-A1.3mf base/a1work "#0E0E10" "#FFFFFF" "#BB1D11"`:
  Bambu Success, warning empty, 0.20, 215 min, 117 g black + 1.8 white + 1.3 red; verify_3mf PASS.  NOT linked on the website yet (owner OK first).
- Pictures sent: renders/split/onbase_4sides.jpg, apart_4sides.jpg, split/mouth_options.jpg.  Waiting for the owner's OK on split + base.
  After OK: colours per part + pause plan at the tilt, fragile check, leak sheet, READY files (U1 lady, U1 dog), upright-vs-tilt report.
- ROUND 4 FACE (2026-12-20 ~02:00, owner: "fix girl eyebrows and heard edges color leaks why this not getting auto fix?"):
  `tools/brow_shape.py work/s_masks_r3.npz work/s_masks.npz` (brows L 6.31 -> 4.62 mm2, R 2.25 -> 1.97; head 0.84 / 0.77 mm -> tail 0.45) ->
  `bash tools/run_r3.sh` -> bare_edge --faces be9 -> bare_apply (34.4 mm2, 2362 protect skipped) -> islands = k11 (old round kept as k11_r3.npz)
  -> `tools/hairline_fix.py k11 k12` (skin->hair 5.9 mm2, hair->skin 7.1 mm2) -> islands k13 -> `edge_cut.py k13 k14 --zone=-60,-14,-66,-5,128.2,150
  --pairs skin:black --no-protect` (226 triangles cut) = **work/k14.npz**.  Then `bash split/run_split.sh color_r1/work/k14.npz split/partsB`
  (same split numbers as before; dog unchanged; joint path PASS, exact 0.031 mm side touch as before).  Base unchanged (same footprint).
  Why auto-fix missed it: see docs/CIRCLE_LOG.md 2026-12-20.  Lashes not touched (not asked).

## Lady v6 (2026-12-23 ~23:35): v5 with flat soles, THE file; v5 in `old/`
`split8/v24/a9_soles.py` (fill kept 0.3 mm inside the pockets of the base that is already printed) -> `split8/v24/p_lady6.sh`. On the floor 971 -> 1251 mm2 (shoe 610, knee 534, toe 107). 16 h 15; layer 177 (+3 h 26) Light Beige -> Simply Silver, 387 (+7 h 13) Black -> Apricot, 569 (+10 h 48) Simply Silver -> Pure White, 601 (+11 h 29) Yellow -> Black. verify, check_ready, plate map, line, air check PASS; colours 0.00 mm2 wrong; no support on the face.

## v7, 24 Dec: white shoes
Owner: "Use white for shoe" + "make sure shoes are flat and glues correctly". `split8/v24/a10_white_shoes.py`: the shoes are all that the first spool of that head prints below layer 177, so only the colour of filament 1 changed (Light Beige -> Pure White); paint, supports, stops untouched. Start Pure White, Black, Royal Blue, Yellow; layer 177 Pure White -> Simply Silver, 387 Black -> Apricot, 569 Simply Silver -> Pure White, 601 Yellow -> Black; 16 h 15.
Seat in the printed base (pockets 1 mm deep): shoe 609 of 724 mm2, knee 534 of 563, back toe 107 of 127, all three on one plane, she can slide 0.32 mm, overlap 0. Muffin v4 (already printing): 2635 of 3381 mm2, slide 0.56-0.9 mm. verify, check_ready, read-back 0.00 mm2, air 0, settings all listed, plate map: pass.

## v8, 24 Dec: her face, eight circles (THE FILE TO PRINT)
Owner drew 8 circles on the v7 face picture: "Now fix them quickly and make sure from next all get catch". `split8/v24/a11_face.sh` (patches in `a11_patches/`, drawn on close-ups with `scripts/auto/poly_paint.py`) -> `p_lady8.sh`: stubs of hair strands at the parting and both ragged temples = black with a smooth edge, notched lash filled, white to the inner eye corners, white off the lower lip, both mouth corners dark as in the approved picture. Clay not moved, 0.24 mm2 changed outside the face. 16 h 14; layer 177 (+3 h 27), 387 (+7 h 14), 569 (+10 h 49), 601 (+11 h 30), colours as v7. verify, check_ready with the new face report, read-back 0.00, air 0, plate map, settings: pass. Left: one black fleck under 0.2 mm inside the upper lip at her left mouth corner, seen only from below.

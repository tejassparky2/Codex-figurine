# Couple, green saree + white kurta / green dhoti (semi-realistic), job started 2026-12-07

Owner sent the customer's render (`input/customer_render.png`, 559 x 838) with "3d model for this".

## Art checklist (docs/ART_CHECKLIST.md) on the original
- Fingers: his right hand on her arm 4 + thumb hidden behind her arm; her left hand on his shoulder 4 + thumb behind;
  her clasped hands: top 4 + thumb, lower 4 + thumb hidden. Natural pose; recount on the mesh.
- Bindi (forehead) + sindoor (hair parting): FAIL -> removed in the art, paint flat later (RULES 3.6).
- Nose ring (nath): tiny gold ring -> would be a lump; removed in the art, paint flat gold later if wanted.
- Clothes: ribbed saree, knit kurta texture -> asked plain; v2 smoother (kurta keeps a light knit).
- Hair: his chunky locks OK; hers a coiled bun (RULES 3.7 says brides: jasmine veni, never a bun) -> owner to decide.
- Glasses (his): thick black frames -> fragile parts gate after export.
- Whole figure in frame, white background. No back view: Tripo invents the back (couple: front only is allowed).
- Colours: white, green, gold, orange, skin, black = 6 for 4 heads -> pause plan needed (count stops at the tilt).

## Edits (scripts/edit_render.py, fal, branch from the pristine original each time)
- clean_v1 (-q medium, long prompt): sindoor gone, hair/saree smoother, bindi + nose ring STILL there. Rejected.
- clean_v2 (-q high, short numbered prompt): bindi, sindoor, nose ring gone; saree smoother; faces match. Proposed.
  Learnt: one short numbered list of deletions at -q high worked where a long sentence at medium did not.

## Waiting for the owner
- Approve `art/clean_v2.png` + the Tripo spend (H3.5 at ~2 M polycount via Tripo Studio).
- Height 130 / 150 / 180 mm. Her bun: keep (customer art) or veni.

## Owner 2026-12-07: "They need nose ring but make it stronger and deeper so it won't break while removing supp"
- Plan: Tripo from clean_v2 (no ring: Tripo would make an uncontrolled lump). After Tripo, add the nath as DESIGNED
  geometry: a thick gold ring hugging the nostril, fused to the skin along its whole length (no free span), section
  >= 1.9 mm2 (FRAGILE_PARTS), ~0.8-1.0 mm proud, sunk ~0.5 mm into the nose so the join is solid; painted gold.
  Fragile gate with supports at the print tilt on the READY file; renders front / 3/4 / below before sending.

## Owner 2026-12-07: "Can you added correctly as photo and it's 200mm"
- Height **200 mm** (owner's choice for this job; outside the usual 130/150/180 list, RULES 9.12 -> noted, not a new rule).
  U1 bed 270 mm: at -45 deg the plate height is about 200 cos45 + depth sin45 ~ 175 mm, fits.
- Nath as in the photo (`art/zoom_nosering.png`): Maharashtrian beaded nath on HER LEFT nostril (viewer's right):
  a crescent of ~5 gold beads from the top of the nostril wing, curving out and down round the wing to its lower edge.
  Build: beads 1.2-1.5 mm at 200 mm, each sunk ~40 % into the skin and touching its neighbours -> one solid beaded
  relief, no free span; gold; fragile gate with supports at the tilt.
- Bun: kept as in the customer's art (read "as photo"; RULES 3.7 veni rule is for brides).

## Colour / print estimate from the art (owner: "how many colors it has and how we print this?")
- 6 colours: Pure White (kurta, eyes), Grass Green (dhoti, saree, stole, bangles), Gold #FFCC33 (borders, jewellery,
  shoes, nath), Orange (blouse, saree border), Apricot skin, Black (hair, glasses, brows, pupils). Bindi painted flat
  (red, or orange to save a colour). Front-art area: green 38 %, orange 19 %, white 16 %, gold 12 %, skin 12 %, black 4 %.
- Per-height count on the front art (upright, 200 mm; classifier noisy in shadows): the body from ~70 to ~155 mm has
  FIVE colours at the same heights (white kurta, green, gold, orange, skin of the arms/hands) -> no 4-head swap plan
  likely upright; tilt cannot separate the arms from the clothes. Real answer from the mesh: fig.py plan + orient_scan.
- If no plan: split ONLY with the owner's yes: his hand on her arm cut at his wrist under his gold kada, her hand on his
  shoulder cut at her wrist under her bangles (seams hidden under jewellery / behind his shoulder, RULES 5.14). Each
  person alone has <= 4 colours at every height except heads (swaps).
- Owner 2026-12-07: "Not orange it's red" -> blouse + saree border print in **Red** (Nuclear Red #BB1E10). Bindi red =
  same spool, no 7th colour. Palette: Pure White, Grass Green, Gold #FFCC33, Red #BB1E10, Apricot #E6BAA8, Black.

## Tripo (2026-12-07)
- Task 9777c17f-80ec-42d8-afd6-5ce6c8583a85 (Studio), input approved/couple_green_saree_v2.png, H3.5 Preview, Ultra
  Mesh, 2 M polycount, 4K texture, Remove Lighting, PBR. 70 credits (840 -> 770). Record: tasks.json.

## Mesh + one-piece check (2026-12-07 ~23:15)
- GLB: 1 923 024 faces, welded 961 408 verts, **0 open edges, 0 non-manifold, 1 body** (watertight as delivered).
  At 200 mm: 88.9 x 58.4 x 200 mm. Renders intake_glb/ (preview-4-sides, clay-faces, clay-hands). Faces, glasses,
  bead necklaces, bun and bangles all sculpted cleanly; his stole on the back is a blurry green smear in the texture.
- tools/rough_scan.py (texture -> 6 labels by Lab k-means seeded with the palette, islands < 3 mm2 merged):
  area white 11 344 / green 19 159 / gold 5 914 / red 7 672 / skin 5 475 / black 2 747 mm2 (52 311 total).
- **No one-piece plan at any orientation**: turn -90..+90 x tilt 0/+-15/+-30/+-45/-60 all "no plan".
  Upright 6 colours max, >4 colours over 95 mm; at -45: >4 over 69 mm. Not noise: tools/band_report.py shows
  white + green + red + gold + skin each with 100s of mm2 in the same 5 mm bands from 100 to 160 mm upright
  (his kurta + stole + borders, her blouse/border, both people's hands and arms).
- Rough per-person split at x = -3.9 mm (tools/person_scan.py): still >4 at some heights for both (him 30 mm, her
  58 mm upright), but the rough labels carry noise (him 1 % red, her 4 % white) and crossing arms land on the wrong
  side: needs real labels before it means anything.
- Hand-painting gold instead = ~5 900 mm2: not acceptable.

## Split him | her (owner 2026-12-07: "Yes let's split", on model 1 = 9777c17f)
- tools/segment_couple.py (graph cut, PyMaxflow): anchors = his big white kurta components, her red, each side's
  legs below 60 mm, each head's hair cluster, and his LEFT arm hanging behind them (Tripo textured its sleeve red;
  sections seg_m1/sections.png show it as a loop at x -5..9, y > 18, z 115-148). Cut cheap on concave creases.
  Result seg_m1/seg_people.png: seam 310 mm along the contact; his hand on her near arm goes with HER, cut at his
  cuff (gold cuff edge, as planned); the hand Tripo put on her far shoulder has no arm -> hers.
  Mistakes on the way: no back-arm anchor -> his arm went to her; a box anchor y > 13 took a square of her back.
- tools/person_plan.py (rough labels, his red back sleeve counted white): **him 1 stop at tilt -45** (turn -45..-90),
  1 stop upright. **Her 1 stop at tilt -30** (turn -30..+15) or upright; none at -45, once ~37 mm2 of crevice shadow
  (black) and a sliver of his kurta (white) are cleaned. Not yet counted: her designed eye whites.

## Free retry = model 2 (2026-12-07 ~23:21; owner: her face did not match)
- Same task id in Studio; 1 912 676 faces, watertight, 1 body (intake_retry1/). Face compare renders/her_face_compare.jpg
  (art | model 1 | model 2 | clays): model 2 rounder face, softer arched brows, even gentle smile = closer to the art;
  model 1 had a lopsided smirk and a narrower face.
- Model 2 split (seg_r1/seg_people.png): his left arm is a real arm round her back to her far shoulder; it stays his,
  the seam is at his wrist behind her shoulder (back, hidden) + along their sides + his near hand at the cuff.
- person_plan (her crevice black / kurta-sliver white below 160 mm -> green): **him 1 stop at -45 (turn -45..-90),
  her 1 stop at -45 (turn +30..+90)**. Not yet counted: her designed eye whites, the nath.

## Face likeness: model 1 vs model 2 (owner: "Compare which looks closest to art mainly faces checks smiles lips")
- tools/face_compare.py: MediaPipe face landmarks on the art (each face found in its half, upscaled x4) and on front
  texture renders of each head; ratios / inter-ocular distance. Panels faces/faces_her.jpg, faces_him.jpg.
  | /IOD | her art | m1 | m2 | him art | m1 | m2 |
  | smile lift (+ = corners up) | 0.030 | 0.022 | **0.031** | 0.017 | **-0.019 (down)** | 0.002 |
  | smile asymmetry | 0.000 | **0.017 (smirk)** | 0.003 | 0.006 | 0.007 | 0.025 |
  | mouth width | 0.886 | 0.899 | 0.866 | 0.812 | 0.883 | 0.901 |
  | upper / lower lip | .128/.173 | .133/.184 | .117/.170 | .103/.178 | .116/.168 | .106/.173 |
  | face height | 2.585 | 2.570 | 2.469 | 2.590 | 2.516 | 2.539 |
  | eye opening | 0.177 | 0.159 | 0.150 | 0.172 | 0.165 | 0.157 |
  Sum |diff| (13 ratios): her m1 0.19 / m2 0.38, him m1 0.33 / m2 0.41 -> both within ~5 % on proportions.
- Verdict: **model 2**. Its smiles match the art (her even, gentle smile; his calm mouth). Model 1 fails on
  expression: her lopsided smirk, his down-turned frown. Model 2 is off by small amounts (her face ~4 % shorter, eyes
  narrower; his mouth ~11 % wider, a slight one-sided lift); colouring takes care of these: lip outline, designed eyes.
  No regenerate (both did not fail).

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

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

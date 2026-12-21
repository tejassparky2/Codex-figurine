# Scarf lady v8 colour (new Tripo model 101b932a, 150 mm, semi-real) — 2026-12-21

Why a new model: the r8 clay had a squinted right eye (crumpled torn inner-corner fold, crow's feet) and a narrower left eye; owner:
"Why the eyes shape is different on both eyes ... should we regenerate from tripo?" -> art v8 (ChatGPT, eyes only, bust-bride eye
reference) -> upscaled -> Tripo (same settings, 70 cr). Owner for colouring: "let the lashesh be as tripo made trace and color it
perfectly ... use speed mode all tools we used previously", and "do yourself" (no worker agents).

Final mesh: `work/final_v8a.npz` (4,136,894 faces; v/f/l/frgb/protect/parent). Pictures: `renders/v8final/` (sent to the owner).

Chain: `tools/run_v8a.sh` (v0 align -> v1 transfer -> v3 merge -> clay_snap -> v4 eyes -> v5 brows -> v6 teeth -> v7 hairline ->
islands -> v4c cut -> v8 walls -> edge_all), then the gate passes below (bare_apply/v9 -> edge_all x3 -> v7 again on the parting ->
v9 last rows -> v10 biscuit/dog lip -> v11 islands -> v5 --only Rin --trim -> v11). Each step's output is kept in work/ (x3..x11, y1..y3).

| Item | Done? | Numbers | Tool / evidence |
|---|---|---|---|
| Body colours | DONE | approved r8m labels (ICP 0.73 mm median) as the allowed set within 2.5 mm, texture picks among them; 6.4 % changed vs the prior | v0, v1, v3 |
| Eyes: white = whole almond to the lid folds | DONE | W 3.99 / 3.94 mm | v4_eyes, eyemask_*.npz |
| Iris | DONE | d 0.45 W both (1.80 / 1.77 mm), gaze to the dog, white left 1.78 / 1.75, right 0.42 / 0.41 mm, 10 / 13 % under the upper lid, no catchlight; conforming cut = round | v4_eyes + v4c_cut |
| Lashes as Tripo sculpted | DONE | relief ridge traced, closed 0.30 mm + 0.06 mm blur into one band, groove to the white filled; side walls black (v9 on protect: skin -> black only) | v4_eyes, v9 |
| Brows = whole pad | DONE (1 strip) | relief pad (0.14 / her right 0.10 + front-view inner pass); her right brow inner end: a thin pale strip above the black stays (front-view relief says it is forehead slope, not pad); a small black bump on the pad top is sculpted | v5_brows, v8_walls |
| Teeth | DONE | 4 crowns + valleys + fold within 0.25 mm (0.10 below), 5.5 mm2; lips skin | v6_teeth |
| Hairline | DONE | foot of the sculpted hair mass (texture had black 2-3 mm down the forehead); parting carved strands = skin (solid hair) | v7_hairline |
| Fingers on the biscuit | DONE | thumb + knuckles were yellow: bar planes (axis from the biscuit's own flat faces, 2.5 mm thick) -> 39.6 mm2 skin | v10_biscuit |
| Dog upper lip pink | DONE | pink above z 88.2 -> cream 29.1 mm2 | v10_biscuit |
| Islands | DONE | biscuit-underside skin, black spot on the mug, grey on the sweater, yellow on the sleeve (5.8 mm2) | v11_islands_at |

Gates on the final chain (x9 = face fixes done; body fixes after it touch no face edge):
- bare_edge face zone: 46 / 44.5 mm2 (x3) -> 18 / 11.1 -> 13 / 9.2 -> 7 / 2.75 -> 8 / 5.08 -> **4 / 2.53 mm2 HOLD**: 3 rows at the parting (carved strands left skin on purpose) + 1 row 0.37 mm2 her left lash outer end (black on skin, protected eye zone).
- clay_check (x9): uncoloured 0, spill 38 / 8.24 mm2 (most on the dog harness lower strap edge and the lash / brow walls), offcrease 3 / 2.83 mm2: HOLD, looked at, listed below.
- leak_sheet her / dog / body: looked at; the found spots (fingers, mug inside, sleeve, eyelid fleck, dog lip) were fixed above.
- eye_rules: not run (E10: its trace is not valid on traced lash ridges); own table above instead.
- open edges: not re-checked after the cuts; intake had non-manifold 1 -> mesh_fix before the print file.

Still open (said plainly in the message to the owner): parting strands, her right brow inner strip, ragged lash outline at the teeth of
the ridge, small black specks on her right shoe top (trouser hem), a skin speck at her left cuff, harness strap edge spill.
Faces grew to 4.1 M (edge_all ran 4 times): the print-file chain should reduce / weld first.
Print file only after the owner's OK (prints after Krishna; Porter 26 Dec; dog split exists in split/).

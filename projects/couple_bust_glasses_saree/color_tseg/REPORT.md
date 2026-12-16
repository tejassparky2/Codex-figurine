# Tripo Studio segmentation as a PART MAP for the paint (2026-12-16, owner OK, 40 credits, 300 -> 260)
Studio > Segment > Custom > parts mode (puzzle icon), on task a6817c96, prompt listing 27 kinds of part (hair, brows, irises, eye whites, teeth, each bangle, ...). ~2.5 min. Export GLB = 19 nodes, 1,943,860 faces, same faces as our model (nearest-face distance p99 0.015 mm): `models/tripo_seg/bust_tripo_seg_parts.glb` (local). Frame: (x, -z, y) * 130.
`tools/t1_compare.py`: best single colour per part vs our r3o colours: **20.6 % of the surface wrong** (12,446 of 60,467 mm2); skin right 28.5 %, black 64.3 %, white 0 %.
| Clean part (one colour >= 98 %) | Not separated |
|---|---|
| jhumka 100 %, near sleeve 99.7 %, long gold border 99.2 %, glasses 98.9 %, beard + moustache 98.2 % | his hair + face + ear + neck + jacket = ONE part; her hair + face + neck + chest = ONE part; brows, irises, eye whites, bindi: none; teeth merged with lips; 8 bangles = 3 mixed parts + a torn strip; neckline borders 53-69 % |
Verdict: it separates pieces that stand clear of the body; it does not split hair / skin / clothes that flow into each other, and it drops the small face parts. Not usable as the map for the whole figure. Useful only as a starting mask for glasses, beard, jewellery, sleeves, which our tools already get.
Not tested (40 credits each, needs the owner's OK): COLOUR mode (palette icon, prompt "Split the model into brown, black, orange, purple and gold color regions") and Auto > Detailed. One run, one model: no claim beyond that.

# Second run: COLOUR mode (owner "Yes test colour mode", 40 credits, 260 -> 220)
Segment > Custom > palette icon. Prompt: "Split the model into these color regions: skin, black (hair, eyebrows, eyelashes, irises, beard, glasses), white (eye whites, teeth), brown jacket, purple saree and purple bangles, orange blouse, gold (saree borders, earring, gold bangles)." ~2 min, 21 parts, `models/tripo_seg/bust_tripo_seg_colour.glb` (local).
`t1_compare.py colour`, `t2_diff.py colour` (where they disagree), `t3_edges.py` (close-ups).
| | parts mode | COLOUR mode |
|---|---|---|
| surface that differs from r3o | 20.6 % | **7.1 %** (4,280 of 60,465 mm2) |
| skin / black / white right | 28.5 / 64.3 / 0 % | 86.7 / 95.6 / 0 % |
Right: both hairs 99.3 %, jacket 99.4 %, near sleeve 99.7 %, jhumka 99.9 %, faces, necks, ears, hands, glasses + his hair + beard in one black part, most of the borders.
Wrong (Tripo): no irises, whites, brows, teeth, bindi; blouse back = skin (904 mm2); her far forearm = sleeve (796 mm2); saree strip beside her elbow = skin (196 mm2); first 3 bangles = skin; chin beard under the lip and cheek beard missing; edges follow triangles (small saw-teeth on sideburn, moustache, glasses underside, border).
Better than OURS in two places: (1) blouse edge against his jacket (ours spills orange ~1 mm onto the jacket, ~18 mm2 at (19,23,62) and by the neckline); (2) her sideburn point follows the sculpted strands (ours stops short, strands left skin).
Correction: the ragged bindi / neckline border in the first sheet came from copying our labels onto Tripo's bigger triangles; on our real mesh both are clean.
Verdict: good FIRST PASS for the body (2 minutes), not a finished colouring. Use: colour mode -> check each part against the art (back, far arm, bangles) -> our clay_snap + edge_cut for the edges -> our face tools for eyes, brows, teeth, beard. One model only: not proven on a Pixar figure or a full body.

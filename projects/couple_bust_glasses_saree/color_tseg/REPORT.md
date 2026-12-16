# Tripo Studio segmentation as a PART MAP for the paint (2026-12-16, owner OK, 40 credits, 300 -> 260)
Studio > Segment > Custom > parts mode (puzzle icon), on task a6817c96, prompt listing 27 kinds of part (hair, brows, irises, eye whites, teeth, each bangle, ...). ~2.5 min. Export GLB = 19 nodes, 1,943,860 faces, same faces as our model (nearest-face distance p99 0.015 mm): `models/tripo_seg/bust_tripo_seg_parts.glb` (local). Frame: (x, -z, y) * 130.
`tools/t1_compare.py`: best single colour per part vs our r3o colours: **20.6 % of the surface wrong** (12,446 of 60,467 mm2); skin right 28.5 %, black 64.3 %, white 0 %.
| Clean part (one colour >= 98 %) | Not separated |
|---|---|
| jhumka 100 %, near sleeve 99.7 %, long gold border 99.2 %, glasses 98.9 %, beard + moustache 98.2 % | his hair + face + ear + neck + jacket = ONE part; her hair + face + neck + chest = ONE part; brows, irises, eye whites, bindi: none; teeth merged with lips; 8 bangles = 3 mixed parts + a torn strip; neckline borders 53-69 % |
Verdict: it separates pieces that stand clear of the body; it does not split hair / skin / clothes that flow into each other, and it drops the small face parts. Not usable as the map for the whole figure. Useful only as a starting mask for glasses, beard, jewellery, sleeves, which our tools already get.
Not tested (40 credits each, needs the owner's OK): COLOUR mode (palette icon, prompt "Split the model into brown, black, orange, purple and gold color regions") and Auto > Detailed. One run, one model: no claim beyond that.

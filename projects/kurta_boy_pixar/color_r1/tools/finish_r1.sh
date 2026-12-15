#!/bin/bash
# kurta boy colour r1: steps after tools/chain_r1.sh (run from color_r1/work).  IN = chain output (kurta_r1e.npz).
# usage: bash ../tools/finish_r1.sh kurta_r1e.npz   -> kurta_r1.npz (150 mm)
set -e
P=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; S=../../../../scripts
PAL="skin=#E6BAA8,black=#0E0E10,white=#FFFFFF,brown=#4C2C21"
IN=${1:-kurta_r1e.npz}
# 1 whole-model conforming edge cut (bump_gate sawtooth: hairline, brows, collar, hands, feet); protect honoured
$P $S/auto/edge_cut.py $IN kurta_r1f.npz --sigma 0.3 --drift 0.35 --band 0.7 \
   --pairs skin:black,skin:white,skin:brown,white:brown --palette "$PAL"
# 2 sideburns (streaky in the y+-90 head views): stronger smoothing, zone only
$P $S/auto/edge_cut.py kurta_r1f.npz tmp_sb1.npz --sigma 0.6 --drift 0.5 --band 1.0 --zone=-26,-16,-14,6,96,121 --pairs skin:black --palette "$PAL"
$P $S/auto/edge_cut.py tmp_sb1.npz kurta_r1g.npz --sigma 0.6 --drift 0.5 --band 1.0 --zone=16,27,-14,6,96,123 --pairs skin:black --palette "$PAL"
# 3 specks (colour_cleanup), eye windows protected
$P -c "import numpy as np; z=np.load('kurta_r1g.npz'); np.save('person.npy', np.zeros(len(z['f']), 'i1'))"
cat > cleanup.json <<'J'
{"protect_boxes": [[-15.0, -3.6, 104.8, 112.0], [2.6, 14.6, 107.5, 114.6]],
 "specks": {"mm2": 0.3, "face_mm2": 0.3, "face_boxes": []}}
J
$P $S/colour_cleanup.py kurta_r1g.npz kurta_r1h.npz --config cleanup.json --person person.npy
# 4 behind the R ear: colour edge onto the ear crease (clay_check uncoloured 2.5 + spill 5.4 mm2)
cat > cleanup3.json <<'J'
{"protect_boxes": [[-15.0, -3.6, 104.8, 112.0], [2.6, 14.6, 107.5, 114.6]],
 "crease_cuts": [{"name": "behind the R ear", "person": 0, "labels": [0, 1], "box": [-25, -10, 2, 12, 93, 115], "lam": 3}]}
J
$P $S/colour_cleanup.py kurta_r1h.npz kurta_r1k.npz --config cleanup3.json --person person.npy
$P $S/auto/edge_cut.py kurta_r1k.npz kurta_r1l.npz --sigma 0.3 --drift 0.3 --band 0.6 --zone=-26,-9,1,13,92,116 --pairs skin:black --palette "$PAL"
cp kurta_r1l.npz kurta_r1.npz
# NOT used (failed): 3D-majority "smooth" zones on hairline/sideburns/hands/loafers raised the skin|black rough share
# 0.47 -> 0.57 (majority smoothing leaves per-triangle steps that a later edge_cut does not remove).

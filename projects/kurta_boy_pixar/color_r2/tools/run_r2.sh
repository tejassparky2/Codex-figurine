#!/bin/bash
# kurta boy colour r2 (owner circles 1215: fringe hairline, R temple strip, hand in pocket).  Run from color_r2/work.
# IN = ../../color_r1/work/kurta_r1.npz  ->  kurta_r2.npz.  Nothing else changes (eyes, brows, palette).
set -e
P=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; S=../../../../scripts; T=../tools
PAL="skin=#E6BAA8,black=#0E0E10,white=#FFFFFF,brown=#4C2C21"
R1=../../color_r1/work/kurta_r1.npz
$P -c "import numpy as np; z=np.load('$R1'); np.save('person.npy', np.zeros(len(z['f']), 'i1'))"
# 1 crease cuts (colour_cleanup): hands skin|white onto the pocket crease; fringe skin|black (fills the big notches)
cat > cc_a.json <<'J'
{"protect_boxes": [[-15.0, -3.6, 104.8, 112.0], [2.6, 14.6, 107.5, 114.6], [-18.0, -3.0, 111.4, 118.5], [0.5, 16.5, 114.0, 120.5]],
 "crease_cuts": [
  {"name": "fringe hairline (owner circles 1+2)", "person": 0, "labels": [0, 1], "box": [-15, 13, -30, -12, 121.0, 132], "lam": 3},
  {"name": "R hand in pocket (owner circle 4)", "person": 0, "labels": [0, 2], "box": [-14, -6, -10, 3, 39, 51], "lam": 3},
  {"name": "L hand in pocket (same class)", "person": 0, "labels": [0, 2], "box": [12, 22, -7, 5, 38, 51], "lam": 3}]}
J
$P $S/colour_cleanup.py $R1 r2a.npz --config cc_a.json --person person.npy
# 2 fringe: one smooth edge along the sculpted lock tips (front design + decal_refine)
$P $T/fringe_fill.py r2a.npz .
$P $S/decal_refine.py r2a.npz fringe_cls.npy fringe_ids.npy r2b.npz --cam -14 132 40 --win -14 13 121.3 132 --levels 1 --min-mm2 0.15
# 3 R temple: hair edge on the clay crease (front design + decal_refine)
$P $T/temple_edge.py r2b.npz .
$P $S/decal_refine.py r2b.npz temple_cls.npy temple_ids.npy r2d.npz --cam -24 126 40 --win -24 -15.5 104 126 --levels 1 --min-mm2 0.15
# 4 protect mask back (decal_refine drops it): every face whose parent was protected in r1
$P -c "
import numpy as np
r1=np.load('$R1'); z=np.load('r2d.npz'); pp=np.zeros(int(max(r1['parent'].max(), z['parent'].max()))+1, bool)
pp[r1['parent'][r1['protect']]]=True; d={k: z[k] for k in z.files}; d['protect']=pp[z['parent']]; np.savez('r2e.npz', **d)"
# 5 hidden strand walls in the fringe -> black; conforming edge smoothing in the two hair zones
$P $T/fringe_walls.py r2e.npz r2f.npz
$P $S/auto/edge_cut.py r2f.npz r2g.npz --sigma 0.3 --drift 0.35 --band 0.7 --zone=-15,13,-30,-11,121.3,132 --pairs skin:black --palette "$PAL"
$P $S/auto/edge_cut.py r2g.npz kurta_r2.npz --sigma 0.3 --drift 0.35 --band 0.7 --zone=-24.5,-15,-19,4.5,103.5,127 --pairs skin:black --palette "$PAL"

#!/bin/bash
# tseg: Tripo Studio segmentation -> 3 parts (run in color_v3/work).  Final = hybrid: tseg_{saint,cobra,pot}.npz in work/.
set -e
PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; GF=../../../../scripts/qa/glue_fit.py
(cd tseg; $PY tseg_load.py; $PY tseg_label.py)                       # export -> r5 frame, r9b colours on the Tripo faces
# A: the Tripo split as exported, hidden fill = nearest part (11 min): does NOT assemble (kept for the record, tsegq_*)
#(cd tseg; $PY tseg_solid.py 0.35; $PY tseg_post.py)   # then (inline) saint black below z 105 -> nearest own colour = tsegq_*
# B: the hybrid (1 min): r9b solid + pot, Tripo ownership, seat block -> cobra, height-field joint along y
(cd tseg; $PY tseg_hybrid.py; $PY tseg_strays.py)
$PY $GF tseg/tseghp_saint.npz tseg/tseghp_cobra.npz tseg/tseghp_pot.npz --pairs --slide --names saint,cobra,pot --json tseg/tsegh_glue.json || true
$PY tseg/tseg_path.py tseg/tseghp_saint.npz tseg/tseghp_cobra.npz tseg/tsegh_path.json
for p in saint cobra pot; do $PY r7_scan.py tseg/tseghp_$p.npz tseg/tseghp_scan_$p.json 0,-30,-40,-45,-48,-55 --turns 0,15,-15,180; done
(cd tseg; $PY tseg_walls.py tsegh_walls.json saint:tseghp_saint.npz cobra:tseghp_cobra.npz; $PY tseg_seams2.py tsegh_seams2.json tseghp_saint.npz tseghp_cobra.npz tseghp_pot.npz)
$PY r8_diff.py r9bg_saint.npz r9bg_part1.npz r9bg_pot.npz tseg/tseghp_saint.npz tseg/tseghp_cobra.npz tseg/tseghp_pot.npz tseg/tsegh_diff_r9b.json
TAG=tseg $PY r5_renders.py tseg/tseghp saint,cobra,pot "[0,-10.3,115.6]" "[2,-14.3,58.1]"; $PY tseg/tseg_compare.py
for p in saint cobra pot; do cp tseg/tseghp_$p.npz tseg_$p.npz; done

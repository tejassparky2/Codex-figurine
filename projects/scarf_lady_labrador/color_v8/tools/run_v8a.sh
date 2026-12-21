#!/bin/bash
# scarf lady v8 (new Tripo model 101b932a) colour chain, 2026-12-21.  ~3 min.
set -e
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=C:/Users/tejas/Documents/figurines/projects/scarf_lady_labrador; T=$J/color_v8/tools; W=$J/color_v8/work
cd $J/color_v8
$P $T/v0_align.py                                   # turn (-x,-y) + ICP onto final_r8m -> work/v8_aligned.npz
$P $T/v1_transfer.py                                # r8m labels -> new mesh (prior)        -> work/t1.npz
$P $T/v3_merge.py 2.5                               # texture colour among the prior's colours within 2.5 mm, islands < 1.2 mm2 -> work/m1.npz
$P -c "import numpy as np;z=np.load('work/m1.npz');np.savez('work/m1p.npz',v=z['v'],f=z['f'],l=z['l'],frgb=z['rgb'][z['f']].mean(1).astype(np.uint8),protect=np.zeros(len(z['f']),bool))"
$P ../../../scripts/auto/clay_snap.py work/m1p.npz work/h1.npz --reach .8 --skeleton 0.6 | tail -1
$P $T/v4_eyes.py work/h1.npz work/e1.npz            # eyes traced on the clay (+ work/eyemask_*.npz)
$P $T/v5_brows.py work/e1.npz work/b1.npz           # brows = whole sculpted pad
$P $T/v6_teeth.py work/b1.npz work/t1.npz           # teeth = crowns + valleys
$P $T/v7_hairline.py work/t1.npz work/hl1.npz       # hairline = foot of the hair mass
$P ../color_r7/tools/islands.py work/hl1.npz -48,-14,-56,-10,104,150 0.12 --fix work/i1.npz | tail -1
$P $T/v4c_cut.py work/i1.npz work/ec.npz            # eye designs cut into the triangles (round iris), protect
$P $T/v8_walls.py work/ec.npz work/ew.npz           # brow pad side walls black
cd ../color_r1/tools && $P edge_all.py $W/ew.npz $W/x3.npz | tail -1

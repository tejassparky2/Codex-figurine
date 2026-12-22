#!/bin/bash
# run_r5.sh : rebuild color_r5/work/final_r5.npz from color_r1/work/k14.npz (round 5: brows on the clay, bare edges, leaks, lashes, hairline, ear lock, teeth, biscuit).
# Run from anywhere:  bash projects/scarf_lady_labrador/color_r5/tools/run_r5.sh        (about 6 min, one job at a time)
set -e
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/scarf_lady_labrador; T=$J/color_r5/tools; W=$J/color_r5/work
mkdir -p $W $J/color_r5/look; cd $T
rt(){ $P $R/scripts/auto/retouch.py apply $W/$1.npz $W/$2.npz $T/$3 | tail -1; }
$P r5_brows.py $J/color_r1/work/k14.npz $W/b1.npz --sig .45 | tail -1      # 1 brows = whole sculpted pad (crease watershed + cgs relief.paint_h + csmooth)
$P r5_lash.py $W/b1.npz $W/b2.npz | tail -1                               # 2 lashes = whole bead ridge
$P r5_protect.py $W/b2.npz $W/b3.npz                                      # 3 protect = face features only; hairline / body edges free
$P $R/scripts/auto/clay_snap.py $W/b3.npz $W/c1.npz --reach .9 --skeleton .7 --report $W/snap.json | tail -2   # 4 PROVEN: every colour edge onto its clay fold (whole model)
$P r5_hair.py $W/c1.npz $W/h1.npz | tail -1                               # 5 hairline per view (clay_snap leaves skin|black: "no clear line")
rt h1 h2 rt1_hairline.json                                                # 6 PROVEN retouch: top hairline one smooth line through the fringe tips
rt h2 h3 rt2_browtails.json                                               # 7 PROVEN retouch: brow tails follow the pad where it fades (tapered)
$P r5_bsmooth.py $W/h3.npz $W/h4.npz | tail -1                            # 8 csmooth on both brow outlines
rt h4 h5 rt3_lash.json                                                    # 9 her left lash: outer end all black
$P r5_protect.py $W/h5.npz $W/h6.npz
$P r5_bare.py $W/h6.npz $W/c3.npz 2 | tail -1                             # 10 PROVEN bare_edge --fix x2, whole model (protected features given back)
$P $J/color_r1/tools/islands.py $W/c3.npz $W/c4.npz | tail -1             # 11 PROVEN islands
$P r5_unprot_mouth.py $W/c4.npz $W/_m.npz; $P r5_bare.py $W/_m.npz $W/c5.npz 1 | tail -1    # 12 teeth edge onto the clay fold (bare_edge with the teeth free)
rt c5 c6 rt4_earlock.json                                                 # 13 PROVEN retouch: ear lock
$P r5_biscuit.py $W/c6.npz $W/c7.npz | tail -1                            # 14 biscuit box all yellow (pink ran over its end)
rt c7 c7b rt5_sideburn.json                                               # 14b PROVEN retouch: her right sideburn edge on the sculpted line
$P r5_protect.py $W/c7b.npz $W/c8.npz
$P r5_bare.py $W/c8.npz $W/c8b.npz 1 | tail -1                            # 15 bare_edge once more (biscuit bevels)
$P $J/color_r1/tools/islands.py $W/c8b.npz $W/c9.npz | tail -1
$P r5_final.py $W/c9.npz $W/final_r5.npz                                  # 16 keys / dtypes as k14

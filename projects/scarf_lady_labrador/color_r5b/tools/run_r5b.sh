#!/bin/bash
# run_r5b.sh : rebuild color_r5b/work/final_r5b.npz from color_r5/work/final_r5.npz (round 5b: dog nose, dog eyes, biscuit end).  ~1 min.
# Run from anywhere:  bash projects/scarf_lady_labrador/color_r5b/tools/run_r5b.sh
set -e
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/scarf_lady_labrador; T=$J/color_r5b/tools; W=$J/color_r5b/work
mkdir -p $W
$P $T/r5b_biscuit.py $J/color_r5/work/final_r5.npz $W/a1.npz | tail -1            # 1 biscuit = one sculpted box: skin inside its section -> yellow to the finger end (26.2 mm2)
$P $R/scripts/auto/retouch.py apply $W/a1.npz $W/a2.npz $T/rt1_dog.json           # 2 PROVEN retouch: both dog eyes = eyeball ellipse + cream ring 1.6 mm; nose: black below the leather -> cream
$P $R/scripts/auto/retouch.py apply $W/a2.npz $W/a3.npz $T/rt2_grey.json          # 3 grey sliver (applies 0.00 mm2: it is a see-through gap, kept for the record)
$P $T/r5b_final.py $W/a3.npz $W/final_r5b.npz                                     # 4 keys / dtypes as final_r5, open / non-manifold edges
bash $T/be.sh $W/final_r5b.npz r5b                                                # gate: bare_edge her / dog / body
# NOT used (made it worse): bare_edge.py --fix --fix-only 0,1,2,3,4,6,7 on the dog zone put black back on the upper lid (look/l_a4.jpg)
# ---- r5c (from final_r5b): parting + lower lashes.  Grey patch left as designed (approved art: blue / yellow / grey scarf stripes)
$P $R/scripts/auto/retouch.py apply $W/final_r5b.npz $W/c1.npz $T/rt4_parting.json  # 5 PROVEN retouch: parting fan -> skin, hairline along the two hair masses (34.07 mm2 black -> skin)
$P $R/scripts/auto/retouch.py apply $W/c1.npz $W/c2.npz $T/rt3_lowlash.json         # 7 PROVEN retouch: lower lash bead black, 0.35 mm, tapered (1.64 + 1.89 mm2); white / iris untouched
$P $T/r5b_final.py $W/c2.npz $W/final_r5c.npz
bash $T/be.sh $W/final_r5c.npz r5c
# NOT used: bare_edge --fix on the parting rows (0,1,2,3,5,8) pushed the skin higher with a ragged left edge (look/l_c3.jpg)
# ---- r5e (from the coordinator's final_r5d = final_r5b + rt3_lowlash + rt5_parting_black): owner circles on the R35 face
$P $R/scripts/auto/retouch.py apply $W/final_r5d.npz $W/e1.npz $T/rt6_eyes.json              # 1 eyes (pg1 not portable here): reset -> white almond on the sculpted opening -> iris clipped -> lash = bead; lower lash dropped
$P $R/scripts/auto/retouch.py apply $W/e1.npz $W/e2.npz $T/rt7_mouth_temple_hair.json        # 4 mouth corner, 2 left temple rim, 3 forehead line left of the parting (joins rt5)
$P $R/scripts/auto/retouch.py apply $W/e2.npz $W/e3.npz $T/rt8_eyes_mouth.json               # old lash arc above the bead -> skin; mouth corner wedge
$P $R/scripts/auto/retouch.py apply $W/e3.npz $W/e4.npz $T/rt9_temple_slivers.json           # slivers the left-eye design put on grazing temple skin -> skin
$P $R/scripts/auto/retouch.py apply $W/e4.npz $W/e5.npz $T/rt10_lashtop.json                 # top of the sculpted lash bead black (reads solid from level / above)
$P $T/r5b_final.py $W/e5.npz $W/final_r5e.npz
bash $T/be.sh $W/final_r5e.npz r5e

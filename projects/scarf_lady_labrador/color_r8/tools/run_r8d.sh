#!/bin/bash
# r8d (2026-12-20): from final_r8c.  (1) irises on the SCULPTED discs (owner circled the clay: "It had right"): t10_disc.py finds each
# disc (sphere fit + residual), t9_iris.py paints r 0.92 at the disc centres; (2) both outer corners: t8_membrane.py (port of the bust
# r3m m1_membrane: clay fins -> membrane, eyeball vertices never move) + t11_tail.py (one designed lash tail, skin around, conforming cut).
set -e
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=C:/Users/tejas/Documents/figurines/projects/scarf_lady_labrador; T=$J/color_r8/tools; W=$J/color_r8/work; LK=$J/color_r8/look
cd $J
FRAC=0.5 $P $T/t10_disc.py $W/final_r8c.npz $LK/disc_r8d_f0.5
DISC=$LK/disc_r8d_f0.5/disc.json $P $T/t9_iris.py $W/final_r8c.npz $W/j1.npz 0.92
$P color_r5b/tools/r5b_final.py $W/j1.npz $W/j2.npz
XOUT=$W/x_j2.npy $P $T/t14_selfx.py $W/m7.npz $W/j2.npz                                                  # Tripo clay that already crosses itself (220 face pairs)
XSEED=$W/x_j2.npy DISC=$LK/disc_r8d_f0.5/disc.json BACKM=1.2 FRONT=1 $P $T/t8_membrane.py $W/j2.npz $W/n7.npz 0.30 3 2.0   # membrane (+ crossing seeds, stop before crossing)
$P $T/t15_unx.py $W/j2.npz $W/n7.npz $W/n7u.npz                                                              # undo NEW crossings (9 faces)
TAIL=0 DISC=$LK/disc_r8d_f0.5/disc.json CLEARIN=0.9 $P $T/t11_tail.py $W/n7u.npz $W/p10.npz 0.15 1.7 0.6   # corner = the band only, no flick (FACE_LESSONS L6)
$P color_r5b/tools/r5b_final.py $W/p10.npz $W/p11.npz
DISC=$LK/disc_r8d_f0.5/disc.json $P $T/t12_rim.py $W/p11.npz $W/p12.npz 1.25 0.15                         # lower lids (port of bust n2_rim)
$P $T/t15_unx.py $W/p11.npz $W/p12.npz $W/p12u.npz                                                           # undo NEW crossings (40 faces)
$P color_r5b/tools/r5b_final.py $W/p12u.npz $W/p12f.npz
ONLY=l DISC=$LK/disc_r8d_f0.5/disc.json $P $T/t13_almond.py $W/p12f.npz $W/p13l.npz                       # white = sculpted almond, her right eye only (her left: jagged, dropped)
$P color_r5b/tools/r5b_final.py $W/p13l.npz $W/final_r8d.npz
# checks: DISC=... IRIS_R=0.92 f5_measure.py final_r8d f5_r8d.json ; t14_selfx.py p11 p12u ; zoom_all / pics / cmp_pic (REPORT r8d)
# trials kept (keep-all-rounds): i1/i2, i1_r092/i2_r092, k1..k12, k9f (first final, 0.6 mm tail), m7..m12, n7..n13lf (no crossing undo), p10..p13lf

#!/bin/bash
# r8e (2026-12-20/21) from final_r8d: (1) her right outer corner: cut out the self-crossing Tripo clay (+0.6 mm ring) and refill it
# (constrained triangulation + biharmonic lift), band end repainted; owner circles (b)/(d): ONE smooth lower-lid curve per eye from the clay
# margin + paint; (c) her left inner corner; (2) her left lash end squared; (3) hair chip search (found nothing to change).
set -e
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=C:/Users/tejas/Documents/figurines/projects/scarf_lady_labrador; T=$J/color_r8/tools; W=$J/color_r8/work; D=$J/color_r8/look/disc_r8d_f0.5/disc.json
cd $J
DISC=$D $P $T/t16_fill.py $W/final_r8d.npz $W/s1.npz 0.6 2.2;              $P color_r5b/tools/r5b_final.py $W/s1.npz $W/s1f.npz
ONLY=l TAIL=0 DISC=$D $P $T/t11_tail.py $W/s1f.npz $W/s2.npz 0.15 1.7 0.6; $P color_r5b/tools/r5b_final.py $W/s2.npz $W/s2f.npz
DISC=$D $P $T/t17_lowlid.py $W/s2f.npz $W/s3.npz 0.25;                      $P color_r5b/tools/r5b_final.py $W/s3.npz $W/s3f.npz
EYE=r TIP=0.3 DISC=$D $P $T/t18_inner.py $W/s3f.npz $W/s4.npz 0.6;         $P color_r5b/tools/r5b_final.py $W/s4.npz $W/s4f.npz
$P $T/t19_fixes.py $W/s4f.npz $W/s5.npz;                                     $P color_r5b/tools/r5b_final.py $W/s5.npz $W/final_r8e.npz
# pictures: circ_zoom.py renders/r8e/circles_before_after.jpg final_r8d:r8d final_r8e:r8e ; zoom_all ; pics eyes_close / face_close
# trials kept: q1..q5f (corner fill with a 0.3 mm ring: 5 crossing faces left), q5f_final_try.npz, s1..s5f

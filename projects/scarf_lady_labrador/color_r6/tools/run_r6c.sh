# run_r6c.sh : rebuild color_r6/work/final_r6c.npz from color_r5b/work/final_r5h.npz (her upper lashes + her right hairline).  ~2 min + gates.
set -e
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/scarf_lady_labrador; T=$J/color_r6/tools; W=$J/color_r6/work; RT="$P $R/scripts/auto/retouch.py apply"
OUTER_L=1.0 VT=1.2 BAND=0.35 THK=0.9 $P $T/e1_membrane.py $J/color_r5b/work/final_r5h.npz $W/d1.npz   # 1 comb lip -> bevel; OUTER_L = the patch runs 1 mm past her right eye's outer corner
OUTER_L=1.0 VT=1.2 $P $T/e2_band.py $W/d1.npz $W/d2a.npz $T/rt_r6c_band.json 0.05                     # 2 band polygon; old lash black / white off the eyeball -> skin
$RT $W/d2a.npz $W/d2.npz $T/rt_r6c_band.json       # 3 band cut in
$RT $W/d2.npz $W/d3.npz $T/rt_r6b_dash.json        # 4 loose dashes on the temple past her left eye -> skin
$RT $W/d3.npz $W/d4.npz $T/rt_r6b_corner.json      # 5 spikes under the outer end of her left band -> skin
$RT $W/d4.npz $W/d5.npz $T/rt_r6c_tip.json         # 6 her left eye outer tip: one taper (frill, dot, fleck)
$P $T/h1_hairline.py $T/rt_r6c_hair.json           # 7 her right hairline: one spline (j5_hair rule), bands 0.8 hair / 0.9 skin
$RT $W/d5.npz $W/d6.npz $T/rt_r6c_hair.json
$P $J/color_r5b/tools/r5b_final.py $W/d6.npz $W/final_r6c.npz
bash $T/gates.sh $W/final_r6c.npz r6c

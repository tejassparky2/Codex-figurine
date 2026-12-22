# run_r6b.sh : rebuild color_r6/work/final_r6b.npz from color_r5b/work/final_r5h.npz (her upper lashes; r6b = the comb as an OVERHANG, VT=1.2).  ~1.5 min + gates.
set -e
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/scarf_lady_labrador; T=$J/color_r6/tools; W=$J/color_r6/work
VT=1.2 BAND=0.35 THK=0.9 $P $T/e1_membrane.py $J/color_r5b/work/final_r5h.npz $W/c1.npz   # 1 comb lip (thin along the face-front direction) -> membrane; eyeball vertices never move
VT=1.2 $P $T/e2_band.py $W/c1.npz $W/c2a.npz $T/rt_r6b_band.json 0.05                     # 2 band polygon on the bevel; old lash black / white off the eyeball -> skin
$P $R/scripts/auto/retouch.py apply $W/c2a.npz $W/c2.npz $T/rt_r6b_band.json              # 3 band cut into the triangles
$P $R/scripts/auto/retouch.py apply $W/c2.npz $W/c3.npz $T/rt_r6b_dash.json               # 4 loose dashes on the temple past her left eye -> skin (1.19 mm2)
$P $R/scripts/auto/retouch.py apply $W/c3.npz $W/c4.npz $T/rt_r6b_corner.json             # 5 black spikes under the outer end of her left band -> skin (0.78 mm2)
$P $J/color_r5b/tools/r5b_final.py $W/c4.npz $W/final_r6b.npz
bash $T/gates.sh $W/final_r6b.npz r6b
# TRIED, NOT used: f1_edge.py (paint-only: lower edge above the stubs, stubs white -> white saw-tooth in front of the band from below),
#   f3_stub.py (clay_smooth r 0.4 on the stubs: shards, eyeball vertices moved up to 0.6 mm), f2_dash.py (opening + islands: removed only 0.33 mm2).
# NOT done: hairline / temples; bare_edge --fix.  Trace grids for the next worker: look/c3_eyes.jpg (hairR, hairL views).

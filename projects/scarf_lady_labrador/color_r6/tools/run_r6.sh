# run_r6.sh : rebuild color_r6/work/final_r6.npz from color_r5b/work/final_r5h.npz (her upper lashes only).  ~1 min + gates ~3 min.
set -e
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/scarf_lady_labrador; T=$J/color_r6/tools; W=$J/color_r6/work
mkdir -p $W $J/color_r6/look $J/renders/r6
BAND=0.35 THK=0.9 $P $T/e1_membrane.py $J/color_r5b/work/final_r5h.npz $W/m1.npz      # 1 lash comb -> membrane (port of bust r3m m1; positions only, eyeball vertices never move)
$P $T/e2_band.py $W/m1.npz $W/m2a.npz $T/rt_r6_lash.json 0.06                         # 2 band polygon on the bevel + old lash black / white specks off the eyeball -> skin
$P $R/scripts/auto/retouch.py apply $W/m2a.npz $W/m2.npz $T/rt_r6_lash.json           # 3 PROVEN retouch cuts the band into the triangles
$P $J/color_r5b/tools/r5b_final.py $W/m2.npz $W/final_r6.npz                          # 4 keys / dtypes, open / non-manifold edges
bash $T/gates.sh $W/final_r6.npz r6                                                   # gates: bare_edge her head, face_gate, clay_check her head
# NOT used: e2_band_geodesic_NOT_USED.py (r3m m2 as ported: its seed line, the eyeball / lid edge, is a saw-tooth on her comb -> broken band, look/ first try)
# NOT done this round: hairline / temples (bust r3j j5 spline), bare_edge --fix on her head.

# family_four_heart colour r1: design -> paint -> details -> snap to the clay -> smooth cut   (run in color_r1/tools)
set -e
PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; W=../work; PAL=$($PY -c "from common import *;print(PAL)")
$PY f2_design.py $W/b1.npz >/dev/null; $PY f3_apply.py $W/b1.npz $W/f3.npz; $PY h1_details.py $W/f3.npz $W/h1.npz
$PY $R/scripts/auto/clay_snap.py $W/h1.npz $W/h2.npz --reach 1.0 --skeleton 0.7 | tail -4
$PY g1_strap.py $W/h2.npz $W/h2b.npz
$PY $R/scripts/auto/edge_cut.py $W/h2b.npz $W/h3.npz --sigma 0.35 --drift 0.35 --band 0.9 --palette "$PAL" | tail -2
$PY h1_details.py $W/h3.npz $W/h4.npz

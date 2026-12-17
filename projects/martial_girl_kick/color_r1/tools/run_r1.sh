# a0 (extra finger removed) + part map -> b1 -> head frame -> face -> clay snap -> edges -> final   (run in color_r1)
set -e
PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; W=work
$PY tools/b1_body.py >/dev/null; $PY tools/hf.py to $W/b1.npz $W/h0.npz; $PY tools/f_face.py $W/h0.npz $W/h1a.npz; $PY tools/n_stud.py $W/h1a.npz $W/h1b.npz; $PY tools/b_tail.py $W/h1b.npz $W/h1.npz
$PY $R/scripts/auto/clay_snap.py $W/h1.npz $W/h2.npz --reach 1.0 --skeleton 0.7 | tail -6
$PY tools/edge_all.py $W/h2.npz $W/h3.npz
$PY tools/c_fix.py $W/h3.npz $W/h4.npz; $PY tools/hf.py back $W/h4.npz $W/final_r1.npz
$PY tools/sheet.py $W/final_r1.npz $W/final_r1.jpg

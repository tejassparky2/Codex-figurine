# part map -> b1 -> clay snap -> faces -> edges -> final   (run in color_r1)
set -e
PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; W=work
$PY tools/b1_body.py; $PY $R/scripts/auto/clay_snap.py $W/b1.npz $W/h1.npz --reach .8 --skeleton 0.6 | tail -6
$PY tools/heads.py to her $W/h1.npz $W/a.npz; $PY tools/f_face.py her $W/a.npz $W/b.npz; $PY tools/heads.py back her $W/b.npz $W/a.npz
$PY tools/heads.py to his $W/a.npz $W/b.npz; $PY tools/f_face.py his $W/b.npz $W/a.npz; $PY tools/heads.py back his $W/a.npz $W/h2.npz
$PY tools/edge_all.py $W/h2.npz $W/h3.npz
$PY tools/c_fix.py $W/h3.npz $W/final_r1.npz; $PY tools/d_lash.py $W/final_r1.npz $W/final_r2.npz
$PY tools/sheet.py $W/final_r2.npz $W/final_r2.jpg

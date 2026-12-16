# three men colour r1, after f3_apply: details -> edge smoothing -> work/final_r1.npz   (run from the repo root)
PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/birthday_dad_three_men; W=$J/color_r1/work; PAL="skin=#E6BAA8,black=#0E0E10,white=#FFFFFF,grey=#8C979D,brown=#8D4931"; EC="$PY scripts/auto/edge_cut.py"
$PY $J/color_r1/tools/h1_details.py $W/f3.npz $W/h1.npz
$EC $W/h1.npz $W/h2.npz --sigma 0.35 --drift 0.4 --band 0.8 --palette "$PAL" 2>&1 | grep edge_cut:
$EC $W/h2.npz $W/h3.npz --sigma 0.7 --drift 0.5 --band 1.2 --zone=-14,18,-25,25,105,145 --pairs skin:grey --palette "$PAL" 2>&1 | grep edge_cut:
$EC $W/h3.npz $W/h4.npz --sigma 0.7 --drift 0.5 --band 1.2 --zone=-60,60,-25,25,64,109 --pairs white:black,skin:black,skin:white --palette "$PAL" 2>&1 | grep edge_cut:
$EC $W/h4.npz $W/final_r1.npz --sigma 0.6 --drift 0.5 --band 1.0 --zone=-60,60,-25,0,129.5,136 --pairs skin:black --palette "$PAL" 2>&1 | grep edge_cut:

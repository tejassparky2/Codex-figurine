# couple v2 paint: her blue hem under his shirt, his neck behind the fingers, light dots big enough to print (2026-12-23)
cd /c/Users/tejas/Documents/figurines; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; C=projects/couple_hug_brown_blue/ready/v2
$P scripts/auto/fix_spot.py $C/../w/n.npz $C/a1.npz --at=-0.5,-8.1,41.6,1.8 --at=-16.5,-16.1,95.3,1.3 2>/dev/null
$P scripts/fold_pick.py $C/a1.npz $C/a2.npz $C/views.npz "beard r=3.5 b=.12 base=.1 keep=.001 0@422,401;455,435;411,442 3@600,535;680,500"
$P $C/dots.py $C/a2.npz $C/a3.npz; $P scripts/weld_apart.py $C/a3.npz $C/a4.npz | tail -1

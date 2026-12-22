# run_v20.sh : final_v19 -> final_v20 : owner circles of 2026-12-22 on the face close-up (temples, ears, eye corner + lashes, thumb), stripe edge, forehead dots
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; W=work14
set -e; $P tools/v34_surf.py $W/final_v19.npz $W/z1.npz tools/v51_circles.py strandR,templeR,templeL,thumb
set -e; $P tools/v37_linecut.py $W/z1.npz $W/z2.npz tools/v53_lines.py; $P tools/v37_linecut.py $W/z2.npz $W/z3.npz tools/v52_stripe.py
set -e; $P tools/v54_dots.py $W/z3.npz $W/z4.npz -46,-20,-48,-30,130.5,140
$P tools/v55_islands.py $W/z4.npz $W/z5.npz 0.35 --keep 2 --skin 0.06 --at=-15.5,-20.9,97.9,1 --at=-45.3,-27.5,118.4,0.2 --at=-23.9,-30.7,126.8,0.2
$P tools/v37_linecut.py $W/z5.npz $W/z6.npz tools/v56_nick.py; $P tools/v55_islands.py $W/z6.npz $W/final_v20.npz 0.35 --keep 2 --skin 0.06
cp $W/final_v20.npz $W/z7.npz; $P tools/v34_surf.py $W/z7.npz $W/z8.npz tools/v57_lobewall.py; $P tools/v55_islands.py $W/z8.npz $W/final_v20.npz 0.35 --keep 2 --skin 0.06

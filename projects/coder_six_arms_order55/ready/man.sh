# [KEEP=--keep-tile] man.sh : coloured man c9 -> print man m3.npz (hand slots, sign, four spools per height, flat shoes, no melting points)
cd /c/Users/tejas/Documents/figurines; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/coder_six_arms_order55
$P $J/ready/body_print.py $J/color_r1/work/c9.npz $J/ready/m1.npz $KEEP | tail -4; $P $J/ready/m2_colours.py $J/ready/m1.npz $J/ready/m2.npz | tail -6
rm -f $J/ready/m3.npz; $P scripts/weld_apart.py $J/ready/m2.npz $J/ready/m2b.npz | tail -1; $P scripts/weld_safe.py $J/ready/m2b.npz $J/ready/m3.npz 2>&1 | tail -1 | cut -c1-160
$P scripts/fig.py export $J/JOB.yaml $J/ready/w $J/ready/m3.npz --tilt 0 --no-gate --prefix sl 2>&1 | tail -12 | cut -c1-220

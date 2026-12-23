# b4 -> b6: hairline underside, cuff, collar, placket, tee hem, laces  (brows, moustache, beard, eyes are protected)
S=projects/coder_six_arms_order55/color_r1; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; PAL="$(cat $S/pal.txt)"; set -e
$P scripts/qa/spot_fix.py apply $S/work/b4.npz $S/s2 $S/work/b5.npz --pal "$PAL" --keep 0.002 --pin .14
$P scripts/qa/spot_fix.py apply $S/work/b5.npz $S/s3 $S/work/b6.npz --pal "$PAL" --keep 0.002 --pin .14
$P scripts/qa/spot_fix.py apply $S/work/b6.npz $S/s4 $S/work/b7.npz --pal "$PAL" --keep 0.002 --pin .14
$P scripts/qa/spot_fix.py apply $S/work/b7.npz $S/s5 $S/work/b8.npz --pal "$PAL" --keep 0.002 --pin .14

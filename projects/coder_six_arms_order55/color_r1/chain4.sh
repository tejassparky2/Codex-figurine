# b9 (eyes protected only) -> ankles, right brow -> edge_finish on everything incl. hair edges -> c5 -> man.npz (slots, sign) -> checks
S=projects/coder_six_arms_order55/color_r1; D=projects/coder_six_arms_order55/pieces; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; PAL="$(cat $S/pal.txt)"; set -e
$P scripts/qa/spot_fix.py apply $S/work/b9.npz $S/s6 $S/work/b10.npz --pal "$PAL" --keep 0.002 --pin .14
$P $S/tools/small_pieces.py $S/work/b10.npz $S/work/b11.npz --pal "$PAL" any:.5
$P scripts/auto/edge_finish.py $S/work/b11.npz $S/work/c4.npz --pal "$PAL"
$P $S/tools/flatten_loose.py $S/work/c4.npz $S/work/c5.npz
$P $D/body.py $S/work/c5.npz $D/man.npz

# r5 (owner "Try to make theeth as same as art"; r4 = the same line without --art): c7 (chain6) -> one even row of teeth from lip to lip -> c9 -> man.npz
S=projects/coder_six_arms_order55/color_r1; D=projects/coder_six_arms_order55/pieces; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; PAL="$(cat $S/pal.txt)"; set -e
$P scripts/auto/teeth_fill.py $S/work/c7.npz $S/work/c8.npz --pal "$PAL" --at 0.8,-12,103.6 --arch=-12.5,.062 --lean .10 --trim .30 --art $S/teeth_art.json --corner black
$P $S/tools/small_pieces.py $S/work/c8.npz $S/work/c9.npz --pal "$PAL" any:.5
$P $D/body.py $S/work/c9.npz $D/man.npz

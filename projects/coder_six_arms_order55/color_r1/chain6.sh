# r3 (owner "Reduce the size of iris slightly in both eyes"): c5 -> smaller irises (eyes.json) -> sculpted rim follows -> c6 -> man.npz
S=projects/coder_six_arms_order55/color_r1; D=projects/coder_six_arms_order55/pieces; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; PAL="$(cat $S/pal.txt)"; set -e
$P scripts/auto/eye_cut.py $S/work/c5.npz $S/eyes $S/eyes.json $S/work/c5e.npz --pal "$PAL"
$P scripts/auto/iris_rim.py $S/work/c5e.npz $S/eyes $S/eyes.json $S/work/c6.npz
$P $S/tools/small_pieces.py $S/work/c6.npz $S/work/c7.npz --pal "$PAL" any:.5
$P $D/body.py $S/work/c7.npz $D/man.npz

S=projects/coder_six_arms_order55/color_r1; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; PAL="$(cat $S/pal.txt)"; set -e
bash $S/chain1.sh; bash $S/chain2.sh; $P scripts/auto/edge_finish.py $S/work/b8.npz $S/work/c2.npz --pal "$PAL"

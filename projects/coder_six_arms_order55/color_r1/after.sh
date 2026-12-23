S=projects/coder_six_arms_order55/color_r1; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; PAL="$(cat $S/pal.txt)"
$P $S/look.py $S/work/c2.npz $S/work/c2.jpg "face:0,0:0,-16,112:24" "R35:35,0:0,-25,112:40" "L35:-35,0:0,-25,112:40" "earR:55,-15:-15,13,103:12" "earL:-55,-15:16,13,103:12" "chest:0,10:0,-8,66:20" "browR:40,0:-12,-8,122:8" "browL:-40,0:12,-8,122:8" "waist:-30,30:0,-10,46:18" &
$P scripts/qa/off_fold.py $S/work/c2.npz --pal "$PAL" > $S/work/off_fold.txt 2>&1 & wait

# run_r7.sh : rebuild color_r7/work/final_r7.npz from color_r6/work/final_r6c.npz (her teeth corner + eyes in the house semi-real style).  ~1 min + gates.
set -e
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/scarf_lady_labrador; T=$J/color_r7/tools; W=$J/color_r7/work; RT="$P $R/scripts/auto/retouch.py apply"
$RT $J/color_r6/work/final_r6c.npz $W/t1.npz $T/rt_r7_teeth.json     # 1 her left mouth corner: tooth crowns painted skin by r5e rt7/rt8 -> white, one crescent to the corner
$P $T/r7_eyes.py $T/rt_r7_eyes.json 0.42 0.8                          # 2 eye specs: black in almond -> white, iris r = 0.8 x mean opening height (both eyes), 0.42 mm band, old band -> skin
$RT $W/t1.npz $W/t2.npz $T/rt_r7_eyes.json
$P $T/r7_stubs.py $T/rt_r7_stubs.json                                 # 3 her right eye outer third: black stub sides -> white (only 0.29 mm2 reached)
$RT $W/t2.npz $W/t3.npz $T/rt_r7_stubs.json
$P $J/color_r5b/tools/r5b_final.py $W/t3.npz $W/final_r7.npz          # keys / dtypes as final_r5; prints open / non-manifold edges
# gates: bare_edge (be.sh zone), clay_check (head box), eye_rules (frames from color_r6/tools/e0.FR = work/eye_frames_r7.json), leak_sheet
M=$W/final_r7.npz; LK=$J/color_r7/look; PAL="#E6BAA8,#1C1C20,#F4F4F2,#01387B,#FFCC33,#8C979D,#D7CAAB,#F1B3C0"
$P $R/scripts/qa/bare_edge.py $M $W/be_r7_her.json --zone=-60,-12,-66,-8,100,150 --names skin,black,white,blue,yellow,grey,cream,pink --sheet $LK/be_r7_her.jpg --palette "$PAL" --faces $W/be_r7_her.npz --top 40 > $W/be_r7_her.txt 2>&1 || true
$P $R/scripts/clay_check.py $M $LK/clay_r7 --palette "$PAL" --box=-60,-12,-66,-8,100,150 > $W/clay_r7.txt 2>&1 || true
$P $R/scripts/qa/eye_rules.py $M $W/eye_frames_r7.json her --style semi_real --png $LK/er_r7.png --json $W/er_r7.json > $W/er_r7.txt 2>&1 || true
$P $R/scripts/qa/leak_sheet.py $M $LK/leak_r7 --palette "$PAL" --head her=-33,-38,124,11 > $W/leak_r7.txt 2>&1 || true

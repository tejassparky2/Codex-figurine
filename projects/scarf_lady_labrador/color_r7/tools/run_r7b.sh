# run_r7b.sh : rebuild color_r7/work/final_r7b.npz from color_r7/work/final_r7.npz (r7b: eye corners, right stubs, temples, hairline flecks,
# teeth corner bare_edge row, her left upper-lid shelf clay).  ~3 min + gates.  Order matters (bare_edge --fix-only 15 = the row index on u8).
set -e
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/scarf_lady_labrador; T=$J/color_r7/tools; W=$J/color_r7/work; RT="$P $R/scripts/auto/retouch.py apply"
PAL="#E6BAA8,#1C1C20,#F4F4F2,#01387B,#FFCC33,#8C979D,#D7CAAB,#F1B3C0"; NM=skin,black,white,blue,yellow,grey,cream,pink; Z=--zone=-60,-12,-66,-8,100,150
$RT $W/final_r7.npz $W/u1.npz $T/rt_r7b_corners.json          # 1+2 her left outer-corner black streak on the temple skin -> skin (paint only, the clay is smooth there); her right outer frill under the band end -> skin
$P $T/r7b_stubmem.py $W/u1.npz $W/u2.npz                      # 3 r6 membrane on her right eye's outer-third stubs (moved median 0.02 / max 0.26 mm: saw-tooth stays = FAILED, kept: harmless)
$P $T/r7b_stubblack.py $W/u2.npz $W/u2_patch.npy $W/u3.npz    # 3 fallback: the stub patch -> black (one solid band, no white teeth)
$P $T/h3_temple.py $T/rt_r7b_temple.json; $RT $W/u3.npz $W/u4.npz $T/rt_r7b_temple.json      # 4 her left temple strand edge spline (side view)
$RT $W/u4.npz $W/u5.npz $T/rt_r7b_tuft.json                   # 4 skin chip on the lowest strand of her left temple lock -> black
$P $T/islands.py $W/u5.npz -42,-36,-44,-40,131,134.6 0.6 --fix $W/u6.npz          # 4 hairline flecks (< 0.6 mm2 one-colour islands) -> surrounding colour, box 1 (top of her right forehead)
$P $T/islands.py $W/u6.npz -23.6,-20.4,-28.2,-25.4,127,130 0.6 --fix $W/u7.npz    #   box 2 (her left temple)
$P $T/h4_rtemple_top.py $T/rt_r7b_rtemple.json; $RT $W/u7.npz $W/u8.npz $T/rt_r7b_rtemple.json  # 4 her right temple top chips (spline)
$P $R/scripts/qa/bare_edge.py $W/u8.npz $W/_bfix.json $Z --names $NM --palette "$PAL" --top 40 --fix $W/u9.npz --fix-only 15   # 5 teeth corner (skin on white clay) only
$P $R/scripts/qa/bare_edge.py $W/u9.npz $W/be_u9_her.json $Z --names $NM --palette "$PAL" --faces $W/be_u9_her.npz --top 40 > /dev/null || true
$P $T/lid_line.py $W/u9.npz $W/be_u9_her.npz -27.2,-36.18,124.64 1.6 > $W/lid_line1.txt                  # 5 her LEFT upper-lid old lash shelf -> 3D line
$P $T/r7b_lidsmooth.py $W/u9.npz $W/u10.npz $W/lid_line1.txt --r 0.3 --feather 0.25                      #   clay follows paint (eyeball frozen)
$RT $W/u10.npz $W/u11.npz $T/rt_r7b_rcorner.json              # 2 her right outer corner white flecks -> black, specks on the lower lid -> skin
$P $T/h5_rtemple_side.py $T/rt_r7b_rside.json; $RT $W/u11.npz $W/u13.npz $T/rt_r7b_rside.json   # 4 her right temple side: chips in the curtain lock / black teeth past the strand edge
$RT $W/u13.npz $W/u14.npz $T/rt_r7b_rcorner2.json             # 2 her right outer corner seen from below: white on the stub undersides -> black
$P $J/color_r5b/tools/r5b_final.py $W/u14.npz $W/final_r7b.npz
# gates (as run_r7.sh)
M=$W/final_r7b.npz; LK=$J/color_r7/look
$P $R/scripts/qa/bare_edge.py $M $W/be_r7b_her.json $Z --names $NM --sheet $LK/be_r7b_her.jpg --palette "$PAL" --faces $W/be_r7b_her.npz --top 40 > $W/be_r7b_her.txt 2>&1 || true
$P $R/scripts/clay_check.py $M $LK/clay_r7b --palette "$PAL" --box=-60,-12,-66,-8,100,150 > $W/clay_r7b.txt 2>&1 || true
$P $R/scripts/qa/eye_rules.py $M $W/eye_frames_r7.json her --style semi_real --png $LK/er_r7b.png --json $W/er_r7b.json > $W/er_r7b.txt 2>&1 || true
$P $R/scripts/qa/leak_sheet.py $M $LK/leak_r7b --palette "$PAL" --head her=-33,-38,124,11 > $W/leak_r7b.txt 2>&1 || true

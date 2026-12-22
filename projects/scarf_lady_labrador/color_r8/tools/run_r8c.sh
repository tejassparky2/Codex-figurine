# r8c: whole-model sweep from final_r8b (owner: "Please fix all uncolored edges uncolored places colors leaks all use all tools we have")
# + the two outer eye corners looked at zoomed (owner: "Check in every angles positions all zoomed in before sending me").  ~2 min.
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/scarf_lady_labrador; W=$J/color_r8/work; T=$J/color_r8/tools; T7=$J/color_r7/tools
PAL="#E6BAA8,#1C1C20,#F4F4F2,#01387B,#FFCC33,#8C979D,#D7CAAB,#F1B3C0"; NM=skin,black,white,blue,yellow,grey,cream,pink
# 1 bare_edge --fix on 12 printable findings of the whole-body run (numbers = rows of be_r8b_body.txt): scarf grey/blue, her right forehead
#   hair shards (10, 17), hair/scarf, low black/cream, scarf blue/yellow, treat/tongue, scarf/trousers.  NOT the dog eyes (1,2,5,6,31,32: the fix
#   painted a black lid band the art does not have) nor the dog nose (9: the fix notched the edge), nor any eye / hairline row.
$P $R/scripts/qa/bare_edge.py $W/final_r8b.npz $W/be_r8c_fix.json --names $NM --palette "$PAL" --fix $W/c3.npz --fix-only 8,10,16,17,19,20,24,26,27,34,36,38
$P $T7/islands.py $W/c3.npz -42.5,-33.5,-45.0,-37.0,129.5,136.5 0.06 --fix $W/c4.npz            # black chips left on her right forehead
$P $J/color_r5b/tools/r5b_final.py $W/c4.npz $W/c5.npz
# 2 her RIGHT outer corner: every skin face of the sculpted flick within 0.75 mm, above the corner line -> black (one solid lash wing, no skin slits)
ALLVIS=l $P $T/t5_corner.py $W/c5.npz $W/d1.npz 0.75 -0.03
$P $T7/islands.py $W/d1.npz -39.43,-37.63,-39.11,-37.31,119.36,121.16 0.06 --fix $W/d2.npz
# 3 her LEFT outer corner: black flecks on the skin knobs 0.65-1.6 mm past the corner -> skin (the lash ends in the designed tail)
$P $T/t6_tipclear.py $W/d2.npz $W/d6.npz r 0.65 1.6
$P $T7/islands.py $W/d6.npz -25.48,-22.88,-34.91,-32.51,124.28,126.68 0.06 --fix $W/d7.npz
$P $J/color_r5b/tools/r5b_final.py $W/d7.npz $W/final_r8c.npz
# 4 her LEFT outer corner, seen from below (0 / L35 e-25: black and skin bits on the comb end): skin within 0.6 mm of the corner, above the corner
#   line -> black, so the designed tail is one solid flick (0.458 mm2); the knobs past 0.65 mm stay skin (step 3)
mv -f $W/final_r8c.npz $W/f0.npz
ONLY=r ALLVIS=r $P $T/t5_corner.py $W/f0.npz $W/e1.npz 0.6 -0.03
$P $T7/islands.py $W/e1.npz -25.48,-22.88,-34.91,-32.51,124.28,126.68 0.06 --fix $W/e2.npz
$P $J/color_r5b/tools/r5b_final.py $W/e2.npz $W/final_r8c.npz
# 5 one black chip on her right forehead under the hair edge (0.138 mm2, leak sheet yaw 0) -> skin
mv -f $W/final_r8c.npz $W/g0.npz
$P $T7/islands.py $W/g0.npz -39,-34.5,-44.5,-38.5,129.5,133.5 0.15 --fix $W/g2.npz
$P $J/color_r5b/tools/r5b_final.py $W/g2.npz $W/final_r8c.npz

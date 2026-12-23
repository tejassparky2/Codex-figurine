# a1 (tex_cut) -> b4: hair pads, shadow patches, teeth, eyes
S=projects/coder_six_arms_order55/color_r1; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; PAL="$(cat $S/pal.txt)"; set -e
$P $S/tools/hair_pads.py $S/work/a1.npz $S/work/b1.npz --pal "$PAL" --part "browR:-20,-1,-25,3,118.5,128:.24:2.8:.45:-.06:!40:-10,-11,122.3" --part "browL:1,20,-25,3,118.5,128:.24:2.8:.45:-.06:!40:11.3,-11.3,122.5" --part "tache:-16,16,-26,-4,100,110.8:.32:1.8:.20:-.02:30:-5.8,-12.6,106.2/6.2,-13.3,106.4" --part "beard:-30,30,-26,20,82,108:.18:4.0:.6:.05:~150:2.2,-15,90"
$P $S/tools/small_pieces.py $S/work/b1.npz $S/work/b2.npz --pal "$PAL" grey:40 any:1.2 skin:3
$P scripts/qa/spot_fix.py apply $S/work/b2.npz $S/s1 $S/work/b3.npz --pal "$PAL" --keep 0.002 --pin .14
$P scripts/auto/eye_cut.py $S/work/b3.npz $S/eyes $S/eyes.json $S/work/b4.npz --pal "$PAL"

S=projects/coder_six_arms_order55/color_r1; PAL="$(cat $S/pal.txt)"; PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe        (docs/FAST_COLOUR_METHOD.md)
$PY scripts/auto/tex_cut.py projects/coder_six_arms_order55/intake/mesh.npz $S/work/a1.npz $S/colours.json            # body, 20 s
$PY $S/look.py $S/work/a1.npz $S/work/a1.jpg                                                          # 8 sides
$PY scripts/qa/spot_fix.py sheet $S/work/a1.npz $S/s1 --pal "$PAL" --at name:x,y,z:4:yaw,elev          # then picks.json
$PY scripts/qa/spot_fix.py apply $S/work/a1.npz $S/s1 $S/work/a2.npz --pal "$PAL" --keep 0.002 --pin .14
$PY scripts/auto/eye_cut.py $S/work/a2.npz $S/eyes $S/eyes.json $S/work/a3.npz --pal "$PAL"            # comb first: lash_membrane.py
$PY scripts/qa/auto_review.py $S/work/a3.npz $S/ar --pal "$PAL" --top 72                               # look at EVERY sheet, fix
$PY scripts/auto/edge_finish.py $S/work/a4.npz $S/work/final.npz --pal "$PAL"                          # never skip
$PY scripts/colour_pics.py $S/work/final.npz $S/pic --pal "$PAL" --art projects/coder_six_arms_order55/approved/X.png --face "Face:0,0:x,y,z:20"

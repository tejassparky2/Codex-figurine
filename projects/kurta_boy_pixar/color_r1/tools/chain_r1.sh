# kurta_boy_pixar colour r1 chain (after make_printable / sample_texture / facecam / label_fig -> materials.npy)
# design_fig (white_tee_jeans Pixar design, numbers changed) -> clay_eye (eyes re-traced on the sculpt) -> contour_split
# -> scripts/decal_refine (eye windows, 2 levels) -> protect_fig -> kurta_r1x.npz
set -e
P=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
cd /c/Users/tejas/Documents/figurines/projects/kurta_boy_pixar/color_r1/work
OUT=${1:-kurta_r1c.npz}
$P ../tools/design_fig.py > design.log 2>&1
$P ../tools/clay_eye.py
$P /c/Users/tejas/Documents/Codex-figurine/wedding-u1-skill/coloring/contour_split.py printable.npz pre.npy cs.npz --t-iter 10 | tail -1
$P ../../../../scripts/decal_refine.py cs.npz r2/face_cls.npy r2/face_id.npy dr.npz --cam -26 126 80 --win -15.0 -3.6 104.8 112.0 --win 2.6 14.6 107.5 114.6 --levels 2 --clean-everywhere --min-mm2 0.15 | tail -1
$P ../tools/protect_fig.py dr.npz $OUT

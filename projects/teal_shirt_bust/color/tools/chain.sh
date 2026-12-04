# teal_shirt_bust colour chain after labelling: clean -> design -> contour split -> decal refine -> final npz
set -e
P=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
cd /c/Users/tejas/Documents/figurines/projects/teal_shirt_bust/color
$P tools/clean_bust.py
# $P tools/beard_trim.py   # owner 2026-12-04 r5 "smaller beard" REVERTED: "Na revet bust it was good before"
$P tools/design_bust.py
$P /c/Users/tejas/Documents/Codex-figurine/wedding-u1-skill/coloring/contour_split.py printable.npz pre.npy cs.npz --t-iter 10
$P tools/decal_refine.py cs.npz r2/face_cls.npy r2/face_id.npy dr.npz --cam -24 112 80 --win -10 -1.2 90.6 94 --win 2.2 10.4 90.9 94.3 --win -5 6 79.6 82 --levels 2 --clean-everywhere --min-mm2 0.15
$P tools/collar_cut.py dr.npz dr2.npz
$P tools/protect_bust.py dr2.npz final/teal_shirt_bust.npz
$P -c "import numpy as np; z=np.load('dr2.npz'); np.savez('side_tmp.npz', v=z['v'][:,[1,0,2]]*[1,-1,1], f=z['f'], l=z['l'])"
MESH=side_tmp.npz $P tools/labview_bust.py - sideears_dr -16,16,74,100 25 1,-1
MESH=dr2.npz $P tools/labview_bust.py - neckback_dr -25,25,60,100 20 -1
MESH=dr2.npz $P tools/labview_bust.py - face_dr -22,22,66,112 30 1
MESH=dr2.npz $P tools/labview_bust.py - nb_dr2 -12,12,74,84 50 -1

# white_tee_jeans colour chain after labelling (label_fig.py -> materials.npy): design -> contour split -> decal refine
# -> protect -> final npz.  Labels 0 skin, 1 black, 2 white, 3 blue.
set -e
P=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
cd /c/Users/tejas/Documents/figurines/projects/white_tee_jeans/color
$P tools/design_fig.py
$P tools/grow_features.py          # round 2: black over the brow / moustache pad walls (pre.npy in place)
$P /c/Users/tejas/Documents/Codex-figurine/wedding-u1-skill/coloring/contour_split.py printable.npz pre.npy cs.npz --t-iter 10
$P tools/decal_refine.py cs.npz r2/face_cls.npy r2/face_id.npy dr.npz --cam -22 112 80 --win -11.8 -3.2 85.3 91.1 --win 3.0 12.0 84.9 90.8 --win -6.3 5.0 75.3 78.7 --levels 2 --clean-everywhere --min-mm2 0.15
$P tools/protect_fig.py dr.npz final/white_tee_jeans.npz
MESH=dr.npz $P tools/labview_bust.py - final_front -30,30,-1,121 8 1,-1
MESH=dr.npz $P tools/labview_bust.py - final_face -22,22,66,112 30 1
$P -c "import numpy as np; z=np.load('dr.npz'); v=z['v']; a=np.radians(35); c,s=np.cos(a),np.sin(a); np.savez('below_tmp.npz', v=np.c_[v[:,0], v[:,1]*c+(v[:,2]-90)*s, -v[:,1]*s+(v[:,2]-90)*c+90], f=z['f'], l=z['l']); np.savez('above_tmp.npz', v=np.c_[v[:,0], v[:,1]*c-(v[:,2]-90)*s, v[:,1]*s+(v[:,2]-90)*c+90], f=z['f'], l=z['l'])"
MESH=below_tmp.npz $P tools/labview_bust.py - c_below -14,14,74,100 40 1
MESH=above_tmp.npz $P tools/labview_bust.py - c_above -14,14,74,100 40 1
MESH=dr.npz $P tools/labview_bust.py - c_browR -6,1,89.5,96 120 1
MESH=dr.npz $P tools/labview_bust.py - c_browL -1,6,89.5,96 120 1
MESH=dr.npz $P tools/labview_bust.py - c_mous 3,10,76,82.5 120 1

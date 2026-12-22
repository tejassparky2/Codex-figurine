cd /c/Users/tejas/Documents/figurines; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; export PYTHONIOENCODING=utf-8; D=projects/spool_clip; $P $D/show.py
$P - <<'X'
import numpy as np; D='projects/spool_clip/'; z=np.load(D+'clip_M.npz'); v=z['v']; v=np.c_[v[:,2],v[:,0],v[:,1]]; f=z['f']; np.savez(D+'one_flat.npz',v=v[f].reshape(-1,3),f=np.arange(3*len(f)).reshape(-1,3).astype(np.int32),l=z['l'])
z=np.load(D+'scene.npz'); v,f,l=z['v'],z['f'],z['l']; np.savez(D+'scene_flat.npz',v=v[f].reshape(-1,3),f=np.arange(3*len(f)).reshape(-1,3).astype(np.int32),l=l)
X
$P scripts/quick_render.py $D/r $D/scene_flat.npz --pal "${1:-#F4F1EA},#0E0E10,#F1B3C0,#7FB2E5,#3a3a40" --size 1200x1000 --shot out:12:-17,17,-14,14,79,107 --shot all:30 2>&1 | tail -1; $P scripts/quick_render.py $D/o $D/one_flat.npz --pal "${1:-#F4F1EA},#0E0E10,#F1B3C0" --size 1200x1000 --shot free:26 --shot front:0 2>&1 | tail -1

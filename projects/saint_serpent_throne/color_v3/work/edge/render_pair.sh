# render_pair.sh : both arm versions (round U, box U) -> close-up + 4 sides each, one after the other (one GPU job at a time)
PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
for n in u box; do
$PY - $n <<'P'
import sys,numpy as np
V=[];F=[];L=[];k=0
for p in (f"edge/{sys.argv[1]}_final.npz","edge/c4.npz","gluesim/g_pot.npz"):
    q=np.load(p); V.append(q["v"]);F.append(q["f"]+k);L.append(q["l"]);k+=len(q["v"])
np.savez("gluesim/cust2.npz",v=np.vstack(V),f=np.vstack(F)); np.save("gluesim/cust2_l.npy",np.concatenate(L).astype(np.load("gluesim/cust_l.npy").dtype))
P
$PY edge/nama_cust.py; mv ../renders/v2/saint_namam_closeup.jpg ../renders/v2/closeup_$n.jpg
HERO_EXPOSURE=-0.42 HERO_LIGHT=0.5 HERO_DENOISE_CPU=1 HERO_SAMPLES=180 "$B" -b -P gluesim/studio4.py -- gluesim/cust2.npz gluesim/cust2_l.npy gluesim/cust_pal.json ../renders/v2/cust > edge/render_$n.log 2>&1; echo $n $?
$PY edge/sheet4_v2.py; mv ../renders/v2/saint_customer_4sides_v2.jpg ../renders/v2/saint_4sides_$n.jpg; mkdir -p ../renders/v2/$n; cp ../renders/v2/cust_*.png ../renders/v2/$n/
done

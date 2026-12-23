# ragged black edge on the inside of the far lip (tiny crumbled teeth there): one smooth line; t8 -> t9
cd /c/Users/tejas/Documents/figurines; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; W=projects/scarf_lady_labrador/split8/v23
$P -c "
import numpy as np; from scipy.spatial import cKDTree; W='$W/'; v=np.load(W+'views.npz'); z=dict(np.load(W+'t8.npz')); C=z['v'][z['f']].mean(1)
p=np.array([v['C'][y,x] for x,y in ((700,460),(760,440),(820,410),(660,490),(840,380),(790,430))]); print(p.round(1).tolist()); z['protect']=~((cKDTree(p).query(C)[0]<1.5)&(z['l']!=7)); np.savez(W+'t8p.npz',**z)"
$P scripts/auto/edge_finish.py $W/t8p.npz $W/t9.npz --pal projects/scarf_lady_labrador/JOB.yaml --cover 0 --sigma .5,.35 --crumbs 1.0 2>/dev/null | tail -2

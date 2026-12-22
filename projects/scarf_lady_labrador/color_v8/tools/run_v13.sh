# run_v13.sh : v13 body chain from work14/u5.npz (u3 = v30 feats on t3, u4/u5 = v32 islands)  -> work14/u7.npz
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; W=work14
s(){ $P tools/v16_pair_smooth.py $1 $1 $2 $3 "$4" $5 --all 2>/dev/null | tail -1; }
$P tools/v34_surf.py $W/u5.npz $W/u6.npz tools/v35_dog.py || exit 1
B=20,46,-62,-34,77,98; s $W/u6.npz 1 6 $B 0.35; s $W/u6.npz 6 7 $B 0.25; s $W/u6.npz 4 7 $B 0.15; s $W/u6.npz 4 6 $B 0.15; s $W/u6.npz 0 4 14,46,-62,-34,77,98 0.15
$P tools/v34_surf.py $W/u6.npz $W/u7.npz tools/v36_body.py || exit 1
s $W/u7.npz 0 3 -58,-18,-44,-6,94,113 0.3; s $W/u7.npz 1 6 36,62,2,26,64,74 0.3
$P - <<'Q'
import numpy as np
z=dict(np.load('work14/u7.npz'));V,F,L=z['v'].astype(float),z['f'],z['l'];T=V[F];n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);A=np.linalg.norm(n,axis=1);n=n/np.maximum(A,1e-12)[:,None];C=T.mean(1)
m=(C[:,2]<9.75)&(C[:,2]>9.2)&(n[:,2]>.95)&(L!=1);print('base top painted black mm2',A[m].sum()/2);L[m]=1;np.savez('work14/u7.npz',**z)
Q
$P tools/v32_islands.py $W/u7.npz --max 0.05 --fix $W/u7.npz | tail -1

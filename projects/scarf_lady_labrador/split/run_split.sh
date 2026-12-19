# scarf lady split, reproducible (run from projects/scarf_lady_labrador):  bash split/run_split.sh color_r1/work/k14.npz split/partsB
# 1 cut Tripo's oval base (top z 9.72) flat  2 scale to 150.0 mm tall  3 person map (lady | dog meet only at the biscuit/tongue)
# 4 fig.py parts  5 dog relief along its way out (joint_path: el -12 az 72) --clear .1 --up .1  6 exact + path + glue_fit
set -e; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; IN=$1; OUT=$2; mkdir -p $OUT
$P ../../scripts/fig.py soles JOB.yaml $IN $OUT/s1.npz --cut 10.3 --max-cut 11
$P - $OUT <<'EOF'
import sys, numpy as np
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from scipy.spatial import cKDTree
o=sys.argv[1]; z=np.load(o+"/s1.npz"); D={k:z[k] for k in z.files}; V=D["v"].astype(float)
s=150.0/np.ptp(V[:,2]); V=(V-[0,0,V[:,2].min()])*s; D["v"]=V.astype(D["v"].dtype); print("scale %.4f H %.2f"%(s,np.ptp(V[:,2])))
F=D["f"].astype(np.int64); L=D["l"].astype(int); C=V[F].mean(1)
e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); fi=np.tile(np.arange(len(F)),3); q=np.lexsort(e.T[::-1]); e=e[q]; fi=fi[q]; ss=(e[1:]==e[:-1]).all(1); A_,B_=fi[:-1][ss],fi[1:][ss]
box=(C[:,0]>12*s)&(C[:,0]<36*s)&(C[:,2]>(72-10.3)*s)&(C[:,2]<(96-10.3)*s)
m=~box[A_]&~box[B_]; n,c=connected_components(coo_matrix((np.ones(m.sum()),(A_[m],B_[m])),shape=(len(F),)*2),directed=False)
cnt=np.bincount(c[~box]); big=np.argsort(cnt)[::-1][:2]; dog=max(big,key=lambda i:C[c==i,0].mean()); lady=min(big,key=lambda i:C[c==i,0].mean())
P=np.full(len(F),-1); P[c==lady]=0; P[c==dog]=1; P[box&np.isin(L,[6,7])]=1; P[box&np.isin(L,[0,4])]=0
u=P<0; _,j=cKDTree(C[~u]).query(C[u]); P[u]=P[~u][j]; print("lady",(P==0).sum(),"dog",(P==1).sum())
np.savez(o+"/s2.npz",**D); np.save(o+"/person.npy",P.astype(np.int8))
EOF
$P ../../scripts/fig.py parts JOB.yaml $OUT/s2.npz $OUT --person $OUT/person.npy --names lady,dog
$P ../../scripts/qa/joint_relief.py $OUT/lady.npz $OUT/dog.npz $OUT/dog_t.npz --dir=-12,72 --clear .1 --up .1 | tail -1
$P ../../scripts/qa/joint_exact.py $OUT/lady.npz $OUT/dog_t.npz --dir=-12,72 --play .1 | tail -2 || true
$P ../../scripts/qa/joint_path.py $OUT/lady.npz $OUT/dog_t.npz --max-gb 0.5 | tail -1

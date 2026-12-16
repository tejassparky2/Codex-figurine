"""t2_diff.py MODE: biggest connected areas where Tripo's part colour and ours disagree + views from all sides."""
import sys, numpy as np, scipy.sparse as S
from scipy.sparse.csgraph import connected_components as cc
R="C:/Users/tejas/Documents/figurines"; W=R+"/projects/saint_serpent_throne/color_v3/work"; sys.path[:0]=[R+"/scripts",W+"/tools",W]
import rv
M=sys.argv[1]; z=np.load(f"color_tseg/work/{M}.npz"); V,F,p,t,b,ok=[z[k] for k in("v","f","part","ours","best","ok")]
A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2; C=V[F].mean(1)
_,w=np.unique(V.round(4),axis=0,return_inverse=True); f=w.ravel()[F]; e=np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],1); fi=np.tile(np.arange(len(F)),3); s=np.lexsort((e[:,1],e[:,0])); e=e[s];fi=fi[s]; m=(e[1:]==e[:-1]).all(1); a,c=fi[:-1][m],fi[1:][m]
bad=(b!=t)&ok; k=bad[a]&bad[c]&(b[a]==b[c])&(t[a]==t[c]); q=cc(S.coo_matrix((np.ones(k.sum()),(a[k],c[k])),shape=(len(F),)*2),directed=False)[1]
ar=np.bincount(q,A*bad); N=["skin","black","white","brown","purple","orange","gold","red"]
for u in np.argsort(-ar)[:26]:
    g=(q==u)&bad; print(f"{ar[u]:7.1f} mm2 tripo {N[b[g][0]]:7s} ours {N[t[g][0]]:7s} at {C[g].mean(0).round(0)} box {C[g].min(0).round(0)}..{C[g].max(0).round(0)}")
H=["#E6BAA8","#141416","#F4F4F2","#8D4931","#854C83","#D67842","#EFC13A","#BB1D11"]; d=np.where(bad,7,np.where(ok,2,0)); I=[]
for nm,l,h in(("TRIPO",b,H),("OURS",t,H),("differs = red",d,["#777777"]+H[1:])):
    lk=rv.Look(V,F,l,h)
    for y in(0,60,120,180,240,300): I.append(rv.label(lk.shot(np.array([0,0,62.0]),72,y,0,700,mode="lit")[0],f"{nm} yaw {y}"))
rv.grid(I,6).convert("RGB").save(f"color_tseg/work/diff_{M}.jpg",quality=88)

"""chestfix.py IN OUT : orange paint lying on the bare chest beside the cloth -> skin (height above a fitted chest surface), then smooth cut."""
import sys, numpy as np; sys.path[:0]=["../../../../scripts/auto","../../../../scripts","../../../..","../../../../scripts/qa"]
import edge_cut as EC
from scipy.spatial import cKDTree
z=np.load(sys.argv[1]); V,F,L,cap=z["v"].astype(float),z["f"].astype(np.int64),z["l"].astype(int),z["cap"]; c=V[F].mean(1); n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); a=np.linalg.norm(n,axis=1); n/=np.maximum(a,1e-12)[:,None]; a/=2
box=(c[:,0]>-12)&(c[:,0]<12)&(c[:,2]>70)&(c[:,2]<100)&(c[:,1]<-2)&(c[:,1]>-18)&(n[:,1]<0.2); sk=np.flatnonzero(box&(L==0)); T=cKDTree(c[sk])
line=np.abs(c[:,0]-0.25-0.012*(c[:,2]-95))<1.35
q=np.flatnonzero(box&(L==1)&~line); d,i=T.query(c[q],k=40,distance_upper_bound=1.6); ok=np.isfinite(d).sum(1)>=40; q=q[ok]; i=i[ok]; P=c[sk][i]; N=n[sk][i].mean(1); N/=np.linalg.norm(N,axis=1)[:,None]; m=P.mean(1); h=((c[q]-m)*N).sum(1); al=(n[q]*N).sum(1)
hit=q[(np.abs(h)<0.16)&(al>0.93)]; print("orange on bare chest",len(hit),a[hit].sum().round(2),"mm2"); L2=L.copy(); L2[hit]=0
# drop crumbs either way
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); fi=np.tile(np.arange(len(F)),3); o=np.lexsort((e[:,1],e[:,0])); e=e[o]; fi=fi[o]; s=(e[1:]==e[:-1]).all(1); A,B=fi[:-1][s],fi[1:][s]
for _ in range(2):
    k=L2[A]==L2[B]; _,cc=connected_components(coo_matrix((np.ones(k.sum()),(A[k],B[k])),shape=(len(F),)*2),directed=False); ar=np.bincount(cc,a); sm=box&np.isin(L2,(0,1))&(ar[cc]<0.5); L2[sm]=1-L2[sm]
free=box&np.isin(L2,(0,1))&~(line&(c[:,2]>84)); par=np.arange(len(F))
V2,F2,L3,p=EC.cut_region(V,F,L2,free,sigma=0.3,drift=0.2,band=0.8,crease_deg=181.0,valley_k0=0,pairs={(0,1)})
ch=L3!=L[p]; print("changed",(np.linalg.norm(np.cross(V2[F2[:,1]]-V2[F2[:,0]],V2[F2[:,2]]-V2[F2[:,0]]),axis=1)/2)[ch].sum().round(2),"mm2 faces",len(F),len(F2)); np.savez(sys.argv[2],v=V2,f=F2,l=L3,cap=cap[p])
import trimesh; t=trimesh.Trimesh(V2,F2,process=False); print(t.is_watertight,t.body_count)

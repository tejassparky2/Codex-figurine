"""fewer triangles away from colour edges (pymeshlab quadric collapse on selected faces only); edges, faces of the glasses zone untouched.
d1_light.py IN OUT TARGET"""
import sys, numpy as np, pymeshlab as pm, time
from scipy.spatial import cKDTree
z=np.load(sys.argv[1]); V,F,L=z["v"].astype(float),z["f"].astype(np.int64),z["l"].astype(int); n=len(F); t=time.time()
c=V[F].mean(1); e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); fi=np.tile(np.arange(n),3); o=np.lexsort((e[:,1],e[:,0])); A,B=fi[o][::2],fi[o][1::2]
bd=L[A]!=L[B]; mid=(V[e[o][::2][bd,0]]+V[e[o][::2][bd,1]])/2; d,_=cKDTree(mid).query(c,distance_upper_bound=1.,workers=-1)
sel=d>.35; sel&=~((c[:,0]>-40)&(c[:,0]<-11)&(c[:,1]<-5)&(c[:,2]>118)&(c[:,2]<135)); sel&=c[:,2]>.05
print("far from edges",sel.sum(),"of",n)
ms=pm.MeshSet(); ms.add_mesh(pm.Mesh(vertex_matrix=V,face_matrix=F.astype(np.int32),f_scalar_array=sel.astype(float)))
ms.compute_selection_by_scalar_per_face(minq=.5,maxq=2.)
ms.meshing_decimation_quadric_edge_collapse(targetfacenum=int(sel.sum()-(n-int(sys.argv[3]))),selected=True,preservenormal=True,preservetopology=True,optimalplacement=True,planarquadric=True,planarweight=1e-4,qualitythr=.3,autoclean=False)
m=ms.current_mesh(); V2,F2=m.vertex_matrix(),m.face_matrix().astype(np.int64); c2=V2[F2].mean(1)
L2=L[cKDTree(c).query(c2,workers=-1)[1]]
e2=np.sort(np.r_[F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,0]]],1); u,k=np.unique(e2,axis=0,return_counts=True)
a=lambda V,F:np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
print("faces",len(F2),"bad edges",int((k!=2).sum()),"area by colour",np.bincount(L,a(V,F)).round(1),np.bincount(L2,a(V2,F2)).round(1),"tiny",int((a(V2,F2)<1e-9).sum()))
import trimesh; q=V[np.random.default_rng(0).choice(len(V),60000,replace=False)]; dd=np.abs(trimesh.proximity.closest_point(trimesh.Trimesh(V2,F2,process=False),q)[1]); print("shape change p99 %.4f max %.4f mm"%(np.percentile(dd,99),dd.max()),round(time.time()-t),"s")
np.savez(sys.argv[2],v=V2,f=F2.astype(np.int32),l=L2.astype(np.int16))

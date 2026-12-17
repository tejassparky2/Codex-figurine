import sys, numpy as np; sys.path.insert(0,"scripts"); import quick_render as Q, inspect
R="projects/couple_green_saree/color_v8/ready/"; z=[np.load(R+p) for p in ("glasses/g_D.npz","final/bride_face3e.npz")]
for k in z: print(np.bincount(k["l"]), k["v"].min(0).round(1), k["v"].max(0).round(1), k["cap"].sum())
for k in z:
    c=k["cap"].astype(bool); V,F=k["v"],k["f"][c]; G=V[F].mean(1); A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2; n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); n/=np.linalg.norm(n,axis=1)[:,None]+1e-12
    from scipy.sparse.csgraph import connected_components as cc; from scipy import sparse
    m=len(F); I=sparse.coo_matrix((np.ones(3*m),(np.repeat(np.arange(m),3),F.ravel())),shape=(m,len(V))).tocsr(); q=cc(I@I.T)[1]
    for j in np.argsort(-np.bincount(q,A))[:8]:
        w=q==j; print(" cap",A[w].sum().round(1),"mm2 at",(G[w]*A[w,None]).sum(0)/A[w].sum(),"box",G[w].min(0).round(1),G[w].max(0).round(1),"mean normal",((n[w]*A[w,None]).sum(0)/A[w].sum()).round(2))

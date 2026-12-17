"""a1_caps.py IN OUT black_islands... : glue faces take the part's own colour walked over the mesh from their rim (no gold); colour islands under .6 mm2 take the colour round them; islands at the given points -> black"""
import sys, numpy as np; from scipy import sparse; from scipy.sparse.csgraph import connected_components as cc, dijkstra
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16).copy(); cap=z["cap"].astype(bool); g=z["brush_gold"].astype(bool).copy(); n=len(F); G=V[F].mean(1); A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
e=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1); t=np.tile(np.arange(n),3); k=e[:,0]*len(V)+e[:,1]; o=np.argsort(k,kind="stable"); a,b=t[o][::2],t[o][1::2]; L0=L.copy()
m=cap[a]|cap[b]; i=a[m]; j=b[m]; W=sparse.coo_matrix((np.linalg.norm(G[i]-G[j],axis=1)+1e-9,(i,j)),shape=(n,n)).tocsr(); rim=np.unique(np.r_[i[~cap[i]],j[~cap[j]]]); d,_,s=dijkstra(W,directed=False,indices=rim,min_only=True,return_predecessors=True); q=np.flatnonzero(cap&np.isfinite(d)); L[q]=L[s[q]]; g[cap]=False; print("cap faces without a rim path",int((cap&~np.isfinite(d)).sum()))
P=[np.array(list(map(float,p.split(",")))) for p in sys.argv[3:]]
for r in range(3):
    S=L[a]==L[b]; c,q=cc(sparse.coo_matrix((np.ones(S.sum()),(a[S],b[S])),shape=(n,n)),directed=False); ar=np.bincount(q,A); ed=~S; qa=np.r_[q[a[ed]],q[b[ed]]]; lb=np.r_[L[b[ed]],L[a[ed]]]; H=np.zeros((c,8)); np.add.at(H,(qa,lb),1); C=np.stack([np.bincount(q,A*G[:,i]) for i in range(3)],1)/np.maximum(ar,1e-12)[:,None]
    sm=np.flatnonzero((ar<.6)&(H.sum(1)>0)&~np.isin(np.arange(c),q[L==2])&(ar>0)); mp=np.full(c,-1); mp[sm]=H[sm].argmax(1)
    for p in P:
        w=np.flatnonzero(np.linalg.norm(C-p,axis=1)<.6); w=w[ar[w]<6]; mp[w]=1; print("to black",ar[w].round(2))
    w=mp[q]>=0; L[w]=mp[q][w]; print("islands",len(sm),"mm2",ar[sm].sum().round(2)); P=[]
print("cap area by colour",np.bincount(L[cap],A[cap]).round(0),"changed outside caps mm2",A[(L!=L0)&~cap].sum().round(2)); np.savez(sys.argv[2],**{**{k:z[k] for k in z.files},"l":L,"brush_gold":g})

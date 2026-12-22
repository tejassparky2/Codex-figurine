"""b_person.py split8/s1.npz split8/s2.npz split8/person.npy : scale to 150.0 mm, then who owns which face (0 lady, 1 dog); they meet only at the biscuit / tongue"""
import sys,numpy as np
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from scipy.spatial import cKDTree
z=np.load(sys.argv[1]); D={k:z[k] for k in z.files}; V=D['v'].astype(float); s=150/np.ptp(V[:,2]); V=(V-[0,0,V[:,2].min()])*s; D['v']=V.astype('f4'); print('scale %.4f'%s,'size',np.ptp(V,0).round(1))
F=D['f'].astype(np.int64); L=D['l'].astype(int); C=V[F].mean(1)
for k,n in ((7,'tongue'),(4,'biscuit')): m=(L==k)&(C[:,0]>12*s); print(n,C[m].min(0).round(1),C[m].max(0).round(1))
b=(L==4)&(C[:,0]>12*s); lo,hi=C[b].min(0)-2,C[b].max(0)+4
e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); fi=np.tile(np.arange(len(F)),3); q=np.lexsort(e.T[::-1]); e=e[q]; fi=fi[q]; ss=(e[1:]==e[:-1]).all(1); A_,B_=fi[:-1][ss],fi[1:][ss]
box=((C>lo)&(C<hi)).all(1); m=~box[A_]&~box[B_]; n,c=connected_components(coo_matrix((np.ones(m.sum()),(A_[m],B_[m])),shape=(len(F),)*2),directed=False)
cnt=np.bincount(c[~box]); big=np.argsort(cnt)[::-1][:4]; print('pieces outside the biscuit box',[(int(cnt[i]),C[c==i].mean(0).round(0).tolist()) for i in big])
dog=max(big[:2],key=lambda i:C[c==i,0].mean()); lady=min(big[:2],key=lambda i:C[c==i,0].mean()); Pn=np.full(len(F),-1); Pn[c==lady]=0; Pn[c==dog]=1; Pn[box&np.isin(L,[6,7])]=1; Pn[box&np.isin(L,[0,4])]=0; u=Pn<0; _,j=cKDTree(C[~u]).query(C[u],workers=-1); Pn[u]=Pn[~u][j]
x=Pn[A_]!=Pn[B_]; print('lady',(Pn==0).sum(),'dog',(Pn==1).sum(),'seam edges',int(x.sum()),'at',C[A_[x]].min(0).round(1),C[A_[x]].max(0).round(1)); np.savez(sys.argv[2],**D); np.save(sys.argv[3],Pn.astype(np.int8))

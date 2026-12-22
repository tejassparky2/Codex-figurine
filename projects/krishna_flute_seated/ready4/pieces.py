import numpy as np, sys
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as CCo
W='projects/krishna_flute_seated/ready4/'; TH=float(sys.argv[1]) if len(sys.argv)>1 else 22
d=np.load(W+'new.npz'); V,F,l=d['v'].astype(float),d['f'].astype(np.int64),d['l'].astype(int); c=np.load(W+'vis.npz')['c']
u,inv=np.unique(np.round(V,4),axis=0,return_inverse=True); G=inv.ravel()[F]
cr=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); a=np.linalg.norm(cr,axis=1); N=cr/np.maximum(a,1e-12)[:,None]; a/=2; C=V[F].mean(1)
E=np.sort(np.r_[G[:,[0,1]],G[:,[1,2]],G[:,[2,0]]],1); fi=np.tile(np.arange(len(F)),3); k=E[:,0]*len(u)+E[:,1]; o=np.argsort(k,kind='stable'); ks=k[o]; p=np.flatnonzero(ks[1:]==ks[:-1]); A,B=fi[o[p]],fi[o[p+1]]
s=((C[B]-C[A])*N[A]).sum(1)/np.maximum(np.linalg.norm(C[B]-C[A],axis=1),1e-9); ang=np.degrees(np.arccos(np.clip((N[A]*N[B]).sum(1),-1,1))); con=np.where(s>0,ang,-ang)
ok=(con<TH)&(a[A]>1e-7)&(a[B]>1e-7)
n,pc=CCo(coo_matrix((np.ones(ok.sum()),(A[ok],B[ok])),shape=(len(F),len(F))),directed=False)
M=np.zeros((n,5)); np.add.at(M,(pc,l),a); Mv=np.zeros((n,5)); vi=c>=2; np.add.at(Mv,(pc[vi],l[vi]),a[vi]); np.savez(W+'pc.npz',pc=pc,A=A,B=B,con=con)
tot=M.sum(1); main=M.argmax(1); mino=tot-M.max(1); print('pieces',n,'> 0.3 mm2',(tot>.3).sum())
cen=np.array([np.bincount(pc,a*C[:,i],n) for i in range(3)]).T/np.maximum(tot,1e-12)[:,None]
nm=['gold','skin','green','black','white']; q=np.flatnonzero((mino>.25)&(Mv.sum(1)-Mv[np.arange(n),main]>.12)); q=q[np.argsort(-mino[q])]
print('mixed pieces',len(q))
for i in q[:70]:
    j=[t for t in range(5) if M[i,t]>.02]; mm=(pc==i)&(l!=main[i]); mc=np.average(C[mm],axis=0,weights=a[mm])
    print(f'{i:7d} area {tot[i]:8.1f}',' '.join(f'{nm[t]} {M[i,t]:.1f} (seen {Mv[i,t]:.1f})' for t in j),'| odd part at',mc.round(1))

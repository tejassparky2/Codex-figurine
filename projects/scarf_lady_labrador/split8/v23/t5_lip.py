"""t5_lip.py IN VIEWS OUT [D=.55] : after fold_pick: stray pink on the roof -> black, upper teeth on the biscuit side back to cream, and the black lower lip as wide as in the approved picture:
the sculpted groove plus a band of D mm on the lip roll, same on both sides, running out to nothing towards the two mouth corners (there the picture's edge IS the sculpted line)."""
import sys, numpy as np; sys.path[:0]=['.','scripts']
from scipy.spatial import cKDTree; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
from pipeline.conforming_cut import split; from scripts.fold_pick import adj
z=dict(np.load(sys.argv[1])); V,F,L,par=z['v'].astype(float),z['f'].astype(np.int64),z['l'].astype(int).copy(),z['parent']; W=np.load(sys.argv[2]); D=float(sys.argv[4]) if len(sys.argv)>4 else .55
z0=dict(np.load('projects/scarf_lady_labrador/split8/v23/t1b.npz')); L0=z0['l'].astype(int); assert len(L0)==len(L)
C=V[F].mean(1); A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2; a,b,E=adj(F,len(V))
def comp(m): q=m[a]&m[b]; return connected_components(coo_matrix((np.ones(q.sum()),(a[q],b[q])),(len(F),len(F))),False)[1]
mouth=(C[:,1]<-28)&(C[:,2]>72.5)&(C[:,2]<84.2)
c=comp(L==7); k=np.bincount(c[L==7],A[L==7],minlength=c.max()+1); s=(L==7)&(c!=k.argmax()); L[s]=1; print('stray pink',A[s].sum().round(2))
up=np.array([W['U'][y,x] for x,y in ((200,330),(150,400),(170,290),(230,240),(130,440))]); s=mouth&(L0==6)&(L==1)&(cKDTree(up).query(C)[0]<1.3); L[s]=6; print('upper teeth back',A[s].sum().round(2))
c=comp(L==1); big=c==c[cKDTree(C).query(W['F'][930,450])[1]]; m=(big[a]&(L[b]==6))|(big[b]&(L[a]==6)); blk=np.where(big[a],a,b); oth=np.where(big[a],b,a)
m&=mouth[a]&(C[oth,2]<C[blk,2]+np.where(C[blk,0]>40,.4,0))&(np.abs(V[E].mean(1)[:,2]-76.5)<4.2); e=E[m]; q=V[e].mean(1)
# keep only the long lip line, not the undersides of teeth
g=coo_matrix((np.ones(m.sum()),(e[:,0],e[:,1])),(len(V),len(V))); vc=connected_components(g,False)[1]; w=np.linalg.norm(V[e[:,0]]-V[e[:,1]],axis=1)
corn=np.array([W['F'][737,1112],W['C'][478,92]]); t=cKDTree(q); print('corners',corn.round(1),'line',w.sum().round(1),'mm')
sq=np.array([(q[n]*np.exp(-((q[n]-p)**2).sum(1)/.18)[:,None]).sum(0)/np.exp(-((q[n]-p)**2).sum(1)/.18).sum() for p,n in zip(q,t.query_ball_point(q,.9))])
dc=np.linalg.norm(sq[:,None]-corn[None],axis=2).min(1); u=np.clip((dc-4.5)/4,0,1); d=D*u*u*(3-2*u)
ts=cKDTree(sq); near=np.unique(F[mouth&(L==6)]); r,i=ts.query(V[near]); S=np.full(len(V),np.nan); ok=r<1.4; S[near[ok]]=(d[i]-r)[ok]
lab6=(L==6)&mouth&np.isfinite(S[F]).all(1); S2=np.full(len(V),np.nan); vv=np.unique(F[lab6]); S2[vv]=S[vv]
V2,F2,(L2,par2),n=split(V,F,S2,[L,par])[:4]; C2=V2[F2].mean(1); r,i=ts.query(C2); s=(L2==6)&(C2[:,1]<-28)&(C2[:,2]>72.5)&(C2[:,2]<84.2)&(r<d[i])
# not teeth: only what hangs on the outer lip side = below the smoothed line locally
s&=C2[:,2]<sq[i][:,2]+.12
L2=L2.copy(); L2[s]=1; A2=np.linalg.norm(np.cross(V2[F2[:,1]]-V2[F2[:,0]],V2[F2[:,2]]-V2[F2[:,0]]),axis=1)/2; print('band mm2',A2[s].sum().round(2),'cut faces',n)
np.savez(sys.argv[3],v=V2,f=F2,l=L2,parent=par2)

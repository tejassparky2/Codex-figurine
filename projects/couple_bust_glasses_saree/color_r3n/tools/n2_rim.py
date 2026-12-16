"""n2_rim.py IN OUT : bride lids: sculpted comb on the lower rim (and the leftover spikes at the outer corners) -> smooth rim (membrane patch blended, same triangles); white chip in the inner corner of her left eye -> liner black."""
import sys; sys.path[:0]=["../..","../../scripts","color_r3m/tools"]
import numpy as np, scipy.sparse as S, scipy.sparse.linalg as SL, m0, trimesh
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree
z=dict(np.load(sys.argv[1])); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(int); EYE=z["eye"]; C=V[F].mean(1); W1=float(sys.argv[3]) if len(sys.argv)>3 else 0.75
e=np.unique(np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1),axis=0); near=np.zeros(len(V),bool)
for k in "lr": near|=np.linalg.norm(V-m0.Eye(k).o,axis=1)<9
e=e[near[e].all(1)]; ln=np.linalg.norm(V[e[:,0]]-V[e[:,1]],axis=1); G=S.coo_matrix((ln,(e[:,0],e[:,1])),shape=(len(V),)*2).tocsr(); ev=np.zeros(len(V),bool); ev[F[EYE>0]]=True; P=V.copy()
OUT={"l":-1,"r":1}                                                             # outer corner side in the eye frame
for i,k in enumerate("lr",1):
    E=m0.Eye(k); vx,vz=E.xyz(V); mine=np.zeros(len(V),bool); mine[F[EYE==i]]=True; other=np.zeros(len(V),bool); other[F[EYE==0]]=True
    bd=np.flatnonzero(mine&other); du=E.t_up.query(vx[bd])[0]; dl=E.t_lo.query(vx[bd])[0]; low=bd[dl<du+0.02]
    d=dijkstra(G,directed=False,indices=low,min_only=True,limit=2.5); up=E.t_up.query(vx)[0]<E.t_lo.query(vx)[0]
    sel=near&~mine&(d<W1)&(E.t_lo.query(vx)[0]<W1+0.1)&~up
    c0=E.upper[-1]; spk=near&~mine&(np.linalg.norm(vx-(c0+np.array((OUT[k]*0.55,0.25))),axis=1)<1.15)&(np.abs(vz)<3.5)      # outer corner spikes
    lash=np.zeros(len(V),bool); lash[F[(L==1)&(EYE==0)]]=True
    for nm,q in (("lower rim",sel),("outer corner",spk)):
        q=q&~mine; nb=np.zeros(len(V),bool); nb[e[q[e[:,0]],1]]=True; nb[e[q[e[:,1]],0]]=True; R=np.flatnonzero(q|nb)
        for _ in range(2): m=np.zeros(len(V),bool); m[R]=True; n2=m.copy(); n2[e[m[e[:,0]],1]]=True; n2[e[m[e[:,1]],0]]=True; R=np.flatnonzero(n2)
        lo=np.full(len(V),-1); lo[R]=np.arange(len(R)); ee=e[(lo[e]>=0).all(1)]; a,b=lo[ee[:,0]],lo[ee[:,1]]; A=S.coo_matrix((np.ones(2*len(a)),(np.r_[a,b],np.r_[b,a])),shape=(len(R),)*2).tocsr(); Lp=S.identity(len(R))-S.diags(1/np.asarray(A.sum(1)).ravel())@A
        fr=np.flatnonzero(q[R]); fx=np.flatnonzero(~q[R]); Q=(Lp.T@Lp).tocsr() if nm=="outer corner" else (Lp.T@Lp+0.15*Lp).tocsr(); X=SL.spsolve(Q[fr][:,fr].tocsc(),-(Q[fr][:,fx]@P[R[fx]])); mv=np.linalg.norm(X-P[R[fr]],axis=1); P[R[fr]]=X; print(k,nm,"verts",len(fr),"moved p50/p95/max",np.percentile(mv,(50,95,100)).round(3))
# inner corner chip of her left eye (viewer right)
E=m0.Eye("r"); xy,_=E.xyz(C); Aa=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2; chip=(EYE==2)&(L==2)&(xy[:,0]<-1.7); print("corner chip mm2",Aa[chip].sum().round(2)); L[chip]=1
z["v"]=P; z["l"]=L; np.savez(sys.argv[2],**z); t=trimesh.Trimesh(P,F,process=False); print("watertight",t.is_watertight,t.body_count,"zero-area",int((t.area_faces<1e-10).sum()))

"""boy, round 5 (owner circled the bare strip under his brow): after bare_edge.py --fix: lower edge on one smooth line, the brow tip that peeked into the lens pressed flat, both brow outlines evened.
boy_brow.py IN OUT"""
from lash import *; from scipy.sparse.linalg import splu; import bare_edge as BE
M=Mesh(sys.argv[1]); W=View(M,(-28,-15,93,0)); V0=M.V.copy()
# 1 lower edge of the right brow: foot of the clay, read off the grid
P=spl([(-4.6,.3),(-4.1,.14),(-3.5,.06),(-2.9,-.02),(-2.3,-.17),(-1.8,-.37),(-1.3,-.63),(-.8,-.92),(-.3,-1.22),(.1,-1.47)],False); n=W.ids.shape[0]; up=W.sd(np.r_[P,[(.1,3),(-4.6,3)]]); up=ndi.gaussian_filter(up,1.5); D=(-4,4)
def zone(X): q=W.xy(X); d=W.dep(X); return (q[:,0]>-4.35)&(q[:,0]<-.1)&(q[:,1]>-1.9)&(q[:,1]<.75)&(d>D[0])&(d<D[1])
m=zone(M.V); sv=np.full(len(M.V),np.nan); t=W.at(up,M.V[m]); t[np.abs(t)>.4]=np.nan; sv[m]=t; M.cut(sv); C=M.C; i=np.flatnonzero(zone(C)&np.isin(M.L,(0,1))); t=W.at(up,C[i]); old=M.L[i].copy(); L=old.copy(); L[(t>0)&(t<.45)]=1; L[(t<=0)&(t>-.5)]=0; M.L[i]=L; A=M.A[i]; print("lower edge: to black mm2",A[(old==0)&(L==1)].sum().round(2),"to skin",A[(old==1)&(L==0)].sum().round(2))
# 2 the tip in the lens: press flat (least bending), skin
a,b=adj(M.V,M.F); C=M.C; tip=(M.L==1)&(C[:,2]<90.62)&(C[:,2]>89.3)&(np.abs(C[:,0]+26.9)<1.1)&(C[:,1]<-12)&(C[:,1]>-15.2); T=cKDTree(C[tip]); near=np.flatnonzero(np.linalg.norm(C-C[tip].mean(0),axis=1)<3); s=np.zeros(len(M.F),bool); s[near]=(T.query(C[near])[0]<.22)&np.isin(M.L[near],(0,1))&((C[near,2]<90.62)|(M.L[near]==0)); print("tip faces",tip.sum(),"mm2",M.A[tip].sum().round(2),C[tip].min(0).round(1),C[tip].max(0).round(1))
inn=np.zeros(len(M.V),bool); inn[M.F[s]]=True; inn[M.F[~s]]=False; vi=np.flatnonzero(inn); e=np.r_[M.F[:,[0,1]],M.F[:,[1,2]],M.F[:,[2,0]]]; e=np.unique(np.sort(e,1),axis=0); h=np.isin(e,np.unique(M.F[np.isin(M.F,vi).any(1)])).any(1); e=e[h]; nv=len(M.V); w=1/np.maximum(np.linalg.norm(M.V[e[:,0]]-M.V[e[:,1]],axis=1),.02); G=coo_matrix((np.r_[w,w],(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(nv,nv)).tocsr(); dg=np.asarray(G.sum(1)).ravel(); Lp=diags(dg)-G
use=np.unique(np.r_[vi,G[vi].indices]); B=Lp[use]; B=diags(1/np.maximum(dg[use],1e-9))@B; K=(B[:,vi].T@B[:,vi]).tocsc(); o=np.setdiff1d(np.unique(B.indices),vi); X=M.V.copy(); X[vi]=splu(K).solve(-(B[:,vi].T@(B[:,o]@M.V[o]))); mv=np.linalg.norm(X-M.V,axis=1).max(); M.V=X; M.L[s]=0; print("tip pressed flat, max move mm",mv.round(2))
# 3 even both brow outlines
for nm,p in (("R",(-30.5,-17.5,94)),("L",(-41.5,-17.5,95.5))):
    C=M.C; blk=np.flatnonzero(M.L==1); a,b=adj(M.V,M.F); k=M.L[a]==M.L[b]; n,c=cc(coo_matrix((np.ones(k.sum()),(a[k],b[k])),shape=(len(M.F),)*2),directed=False); ci=c[blk[np.linalg.norm(C[blk]-np.array(p),axis=1).argmin()]]; q=((c[a]==ci)&(M.L[b]==0))|((c[b]==ci)&(M.L[a]==0)); c0=(C[a[q]]+C[b[q]])/2; print("brow",nm,"mm2",M.A[c==ci].sum().round(1),"edge points",len(c0))
    if nm=="R": x=W.xy(c0); c0=c0[x[:,1]<np.interp(x[:,0],P[:,0],P[:,1])+.3]      # its top edge was right: leave it
    M.V,M.F,(M.L,M.cap,M.p)=BE.even(M.V,M.F,[M.L,M.cap,M.p],c0,0,1,sig=.12,near=.4); M.t=np.zeros(len(M.F),bool)
M.specks(.1,zone=lambda C:(C[:,1]<-10)&(C[:,2]>89)&(C[:,2]<98)&(C[:,0]<-22)); M.save(sys.argv[2])

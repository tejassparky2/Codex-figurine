"""lash tools on leak/tr.Mesh.  flat(): the skin as it would be without the sculpted spikes (harmonic patch outside a smooth root line).
boy: adopt it (men's lash, owner 2026-12-17 "Men lashesh good for boy").  mom / girl: black = clay standing proud of it, skin stays skin."""
import sys; sys.path.insert(0,"leak"); from tr import *
from scipy.sparse import coo_matrix,diags; from scipy.sparse.linalg import spsolve; from scipy.sparse.csgraph import connected_components as cc; from scipy.spatial import cKDTree
def spl(P,closed=True,n=600):
    P=np.array(P,float); Q=np.r_[P,P[:1]] if closed else P; t,_=splprep(Q.T,s=.0008*len(P),per=int(closed)); return np.array(splev(np.linspace(0,1,n),t)).T
class View:
    """signed distance (mm, + inside) of a closed outline seen from view (x,y,z,yaw), as a field on 3-D points; depth from the front surface"""
    def __init__(s,M,view,hw=6.,ppm=60):
        s.c=np.array(view[:3],float); s.hw=hw; s.ppm=ppm; s.ids,s.f=RD.ortho(RD.EmbreeIds(M.V,M.F),None,RD.view_dir(view[3],0),s.c,hw,hw,ppm); ok=s.ids>=0; i0=np.clip(s.ids,0,None); s.d=ndi.median_filter(np.where(ok,(M.V[M.F[i0]].mean(2)-s.c)@s.f["d"],99),5)
    def sd(s,P):
        m=np.zeros(s.ids.shape,"u1"); cv2.fillPoly(m,[np.c_[(P[:,0]+s.hw)*s.ppm*16,(s.hw-P[:,1])*s.ppm*16].round().astype(np.int32)],1,shift=4); m=m>0; return (ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m))/s.ppm
    def at(s,im,X,order=1,cval=-9): q=RD.project(s.f,X); return ndi.map_coordinates(im,[q[:,1],q[:,0]],order=order,cval=cval)
    def dep(s,X): return (X-s.c)@s.f["d"]      # absolute: relative to the front surface it misread silhouettes and pinned the spike tips
    def xy(s,X): q=RD.project(s.f,X); return np.c_[q[:,0]/s.ppm-s.hw,s.hw-q[:,1]/s.ppm]
def cutat(M,W,im,dep,band=.4):
    sv=np.full(len(M.V),np.nan); m=np.linalg.norm(M.V-W.c,axis=1)<W.hw*1.6; X=M.V[m]; t=W.at(im,X); d=W.dep(X); t[(d<dep[0])|(d>dep[1])|(np.abs(t)>band)]=np.nan; sv[m]=t; M.cut(sv)
def facs(M,W,im,dep):
    C=M.C; i=np.flatnonzero(np.linalg.norm(C-W.c,axis=1)<W.hw*1.6); d=W.dep(C[i]); g=(d>dep[0])&(d<dep[1]); return i[g],W.at(im,C[i[g]])
def flat(M,W,im,box,reach=.75,dep=(-.6,1.2)):
    """vertices outside the root line (im<0), within reach, inside box(x,z of the view): harmonic patch.  returns (faces of the patch, new V)"""
    cutat(M,W,im,dep); i,t=facs(M,W,im,dep); q=W.xy(M.C[i]); w=i[(t<0)&(t>-reach)&box(q[:,0],q[:,1])&(M.L[i]!=6)]
    a,b=adj(M.V,M.F); s=np.zeros(len(M.F),bool); s[w]=True; k=s[a]&s[b]; n,c=cc(coo_matrix((np.ones(k.sum()),(a[k],b[k])),shape=(len(M.F),)*2),directed=False); ar=np.bincount(c[w],M.A[w],minlength=n); s&=ar[c]>.004; w=np.flatnonzero(s)
    inn=np.zeros(len(M.V),bool); inn[M.F[w]]=True; inn[M.F[~s]]=False; vi=np.flatnonzero(inn); e=np.r_[M.F[w][:,[0,1]],M.F[w][:,[1,2]],M.F[w][:,[2,0]]]; e=np.unique(np.sort(e,1),axis=0); N=len(M.V); G=coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(N,N)).tocsr()
    Gi=G[vi]; L_=diags(np.asarray(Gi.sum(1)).ravel())-Gi[:,vi]; o=np.flatnonzero(~inn); rhs=Gi[:,o]@M.V[o]; V=M.V.copy(); V[vi]=np.c_[[spsolve(L_.tocsc(),rhs[:,k]) for k in range(3)]].T
    print("patch faces",len(w),"moved verts",len(vi),"max move",np.linalg.norm(V-M.V,axis=1).max().round(2)); return w,V
def bent(V,F,w):
    """folded faces in the patch: neighbours whose normals oppose"""
    n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); l=np.linalg.norm(n,axis=1); a,b=adj(V,F); s=np.zeros(len(F),bool); s[w]=True; k=s[a]&s[b]&(l[a]>1e-9)&(l[b]>1e-9); return int((((n[a[k]]*n[b[k]]).sum(1)/(l[a[k]]*l[b[k]]))<-.2).sum()),int((l[w]<2e-7).sum())
def union(W,P): return ndi.gaussian_filter(W.sd(np.array(P,float)),2)
def disk(W,c,r): n=W.ids.shape[0]; X,Z=np.meshgrid(np.arange(n)/W.ppm-W.hw,W.hw-np.arange(n)/W.ppm); return r-np.hypot(X-c[0],Z-c[1]),X,Z
def eye(M,view,root,low,tips,tbox,side,D,ball=None,iris=None,catch=None,thr=.13,rch=1.,hard=False,act=lambda x,z:np.ones(len(x),bool)):
    """root: smooth lash line nose -> outer corner; low: points closing it under the eye; tips: polygon round the spikes; ball: eye opening; iris (cx,cz,r); catch (cx,cz,r)"""
    W=View(M,view); P=np.r_[spl(root,False),np.array(low,float)]; R=union(W,P); T=union(W,tips); 
    cutat(M,W,R,D); w,V=flat(M,W,R,tbox,rch,D); C1=V[M.F[w]]; B=np.random.default_rng(0).dirichlet((1,1,1),(len(w),6)); tr=cKDTree(np.einsum("nkj,njd->nkd",B,C1).reshape(-1,3))
    vi=np.unique(M.F[w]); S0=M.V.copy(); pr=tr.query(M.V[vi])[0]; sv=np.full(len(M.V),np.nan); sv[vi]=pr
    e=np.r_[M.F[w][:,[0,1]],M.F[w][:,[1,2]],M.F[w][:,[2,0]]]; G=coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(len(M.V),)*2).tocsr()[vi][:,vi]; dg=np.asarray(G.sum(1)).ravel()
    for _ in range(3): pr=.5*pr+.5*(G@pr)/dg          # smooth the height a little: no ragged edge
    sv[vi]=pr-thr; M.cut(np.where(np.abs(sv)<.3,sv,np.nan)); w=None
    HT=cKDTree(S0[vi]),pr
    if ball is not None:
        Bs=union(W,spl(ball)); di_,X,Z=disk(W,iris[:2],iris[2]); nose=(X-iris[0])*side; ir=np.where(nose<0,1.,di_); wh=(Bs>0)&(ir<0); k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*int(.12*W.ppm)+1,)*2); wh=cv2.morphologyEx(wh.astype("u1"),cv2.MORPH_OPEN,k)>0; lb,n_=ndi.label(wh); wh=lb==(np.bincount(lb[wh]).argmax()) if n_ else wh
        ws=ndi.gaussian_filter((ndi.distance_transform_edt(wh)-ndi.distance_transform_edt(~wh))/W.ppm,2); ca=disk(W,catch[:2],catch[2])[0]
        for g in np.arange(-3.3,3.31,.13):      # the eyeball triangles are too coarse for a thin white wedge: grid them first
            for im in (X-g,Z-g):
                sv=np.full(len(M.V),np.nan); m=np.linalg.norm(M.V-W.c,axis=1)<8; Y=M.V[m]; h=W.at(im,Y); d_=W.dep(Y); h[(d_<D[0])|(d_>D[1])|(np.abs(h)>.45)|(W.at(Bs,Y)<-.12)]=np.nan; sv[m]=h; M.cut(sv)
        for s in (Bs,ws,ca): cutat(M,W,s,D)
    if hard: cutat(M,W,T,D)
    i,r=facs(M,W,R,D); q=W.xy(M.C[i]); t=W.at(T,M.C[i]); A=M.A; old=M.L.copy(); near=(r>-1.6)&act(q[:,0],q[:,1])&np.isin(M.L[i],[0,1,2])
    if ball is not None:
        b=W.at(Bs,M.C[i]); a=W.at(ws,M.C[i]); c=W.at(ca,M.C[i]); up=q[:,1]>np.interp(q[:,0]*side,[-9,-2,2,9],[low[0][1]]*2+[low[-1][1]]*2) if False else True
        M.L[i[near&(b>0)]]=np.where((a>0)|(c>0),2,1)[near&(b>0)]; lash=near&(b<=0)&(r>0)&lashzone(q,root,side); skin=near&(b<=0)&~lash&(b>-1.6); M.L[i[lash]]=1; M.L[i[skin&(r>0)]]=0
    else: lash=near&(r>0)&(M.L[i]==0)&lashzone(q,root,side)&(r<.45); M.L[i[lash]]=1
    o=near&(r<=0)&(r>-.95)&(M.L[i]!=2)&((b<=0) if ball is not None else True); dd,kk=HT[0].query(M.C[i[o]],k=3); ww=1/(dd+1e-3)**2; d=(HT[1][kk]*ww).sum(1)/ww.sum(1); d[dd[:,0]>.3]=0; sp=((d>thr)|(r[o]>-.2)|hard)&(t[o]>0); M.L[i[o]]=np.where(sp,1,0)
    print("changed mm2",{(int(x),int(y)):round(float(A[(old==x)&(M.L==y)].sum()),2) for x in (0,1,2) for y in (0,1,2) if x!=y})
def lashzone(q,root,side):
    """above the line nose end - outer end of the root"""
    a,b=np.array(root[0],float),np.array(root[-1],float); return (q[:,1]-a[1])-(b[1]-a[1])*(q[:,0]-a[0])/(b[0]-a[0])>-.02

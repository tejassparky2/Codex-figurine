"""n1_eyes.py who IN.npz OUT.npz [LASH] : irises as true circles cut on the eyeball; groom lash = thin band on the surface; bride lower-lid comb smoothed.
Groom iris = the sculpted disc (r 1.30).  Bride iris = right edge on the sculpted disc's right edge, r 1.30 toward the groom (art: iris touches that corner)."""
import sys, json; sys.path[:0]=["../..","../../scripts","color_r3m/tools"]
import numpy as np, scipy.sparse as S, scipy.sparse.linalg as SL
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree
from pipeline import conforming_cut as CC
who,src,dst=sys.argv[1:4]; LASH=float(sys.argv[4]) if len(sys.argv)>4 else 0.30
z=np.load(src); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(int); ex=[k for k in z.files if k not in("v","f","l")]; X=[z[k] for k in ex]
def adj(F):
    e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); fi=np.tile(np.arange(len(F)),3); o=np.lexsort((e[:,1],e[:,0])); e=e[o]; fi=fi[o]; s=(e[1:]==e[:-1]).all(1); return fi[:-1][s],fi[1:][s]
def comps(m,A,B): k=m[A]&m[B]; return connected_components(S.coo_matrix((np.ones(k.sum()),(A[k],B[k])),shape=(len(m),)*2),directed=False)[1]
def area(V,F): return np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
T={k:dict(np.load(f"color_r3n/work/tr_{who}_{k}.npz")) for k in "lr"}
EYE=np.zeros(len(F),np.int8)                                                  # 1 = l eyeball, 2 = r eyeball
C=V[F].mean(1)
if who=="bride":
    import m0
    q=np.load("color_r3k/parts/bride.npz"); Vq,Fq,Lq=q["v"].astype(float),q["f"].astype(np.int64),q["l"].astype(int); Cq=Vq[Fq].mean(1)
    eyes=[np.asarray(m0.FR[f"eye_{k}_3d"],float) for k in "lr"]; bl=m0.LS.shelf_faces(Vq,Fq,Lq,eyes,np.asarray(m0.FR["up"],float))[0]; thin=np.zeros(len(Fq),bool); thin[bl]=True
    for i,k in enumerate("lr"): m=m0.eyeball(m0.Eye(k),Vq,Fq,Lq,Cq,thin); d=cKDTree(Cq[m]).query(C)[0]; EYE[d<1e-5]=i+1
else:
    for i,k in enumerate("lr"): EYE[T[k]["faces"]]=i+1
    A,B=adj(F)
    for i in (1,2):                                                           # fill pin holes / drop crumbs of the traced set
        for val in (True,False):
            m=(EYE==i)==val; near=np.linalg.norm(C-T["lr"[i-1]]["eye"],axis=1)<5; m&=near; cc=comps(m,A,B); ar=np.bincount(cc[m],area(V,F)[m],minlength=cc.max()+1); sm=m&(ar[cc]<0.3); EYE[sm]=0 if val else i
print(who,"eyeball mm2",[area(V,F)[EYE==i].sum().round(2) for i in (1,2)],"labels",[np.unique(L[EYE==i],return_counts=True) for i in (1,2)])
IR={("groom","l"):(0.20,0.17,1.30),("groom","r"):(-0.17,0.12,1.30),("bride","l"):(-0.35-1.30,0.55,1.30),("bride","r"):(-0.45-1.30,0.0,1.30)}
def uv(k,P): t=T[k]; q=P-t["eye"]; return np.c_[q@t["R"],q@t["U"]],q@t["N"]
for i,k in enumerate("lr",1):
    cx,cy,r=IR[who,k]; p,_=uv(k,V); s=r-np.hypot(p[:,0]-cx,p[:,1]-cy); on=np.zeros(len(V),bool); on[F[EYE==i]]=True; s[~on|(np.abs(s)>0.5)]=np.nan
    V,F,A_,n=CC.split(V,F,s,[L,EYE]+X); L,EYE,X=A_[0],A_[1],list(A_[2:]); C=V[F].mean(1); p,_=uv(k,C); e=EYE==i; L[e]=np.where(np.hypot(p[e,0]-cx,p[e,1]-cy)<r,1,2)
    a=area(V,F); w=T[k]["outline"]; print(" eye",k,"iris mm2",a[e&(L==1)].sum().round(2),"white",a[e&(L==2)].sum().round(2),"iris/opening width",round(2*r/np.ptp(w[:,0]),2))
if who=="groom":
    A,B=adj(F)
    for i,k in enumerate("lr",1):
        t=T[k]; ol=t["outline"]; p,h=uv(k,C); near=(np.abs(p)<np.array((4.2,2.2))).all(1)&(h>-2.0)&(h<1.6)&(EYE==0); d2=cKDTree(ol).query(p[near])[0]; old=np.zeros(len(F),bool); old[np.flatnonzero(near)[d2<1.15]]=True; old&=L==1
        cc=comps(L==1,A,B)                                                  # only black that belongs to the lash (its own near piece), never the frame
        cl=comps(old,A,B); ar=np.bincount(cl[old],area(V,F)[old],minlength=cl.max()+1); print("   old lash pieces",np.sort(ar[ar>0])[::-1][:6].round(2)); L[old]=0
        # upper line: outline between the corners, upper side
        xl,xr=ol[:,0].min(),ol[:,0].max(); g=np.linspace(xl,xr,200); up=np.array([ol[np.abs(ol[:,0]-x)<0.06,1].max() for x in g]); lo=np.array([ol[np.abs(ol[:,0]-x)<0.06,1].min() for x in g]); tu,tl=cKDTree(np.c_[g,up]),cKDTree(np.c_[g,lo])
        ve=np.zeros(len(V),bool); ve[F[EYE==i]]=True; reg=near; vr=np.zeros(len(V),bool); vr[F[reg]]=True; pv,_=uv(k,V); sd=np.flatnonzero(ve&vr); du=tu.query(pv[sd])[0]; dl=tl.query(pv[sd])[0]; sd=sd[(du<0.35)&(du<dl+0.02)]
        x=(pv[sd,0]-xl)/(xr-xl); outer=x if k=="r" else 1-x; w=LASH*np.clip((1-np.abs(2*x-1))/0.22,0.15,1)                 # tapers to both corners
        Fr=F[reg]; e=np.unique(np.sort(np.r_[Fr[:,[0,1]],Fr[:,[1,2]],Fr[:,[2,0]]],1),axis=0); ln=np.linalg.norm(V[e[:,0]]-V[e[:,1]],axis=1); G=S.coo_matrix((ln,(e[:,0],e[:,1])),shape=(len(V),)*2).tocsr()
        dd,_,srcs=dijkstra(G,directed=False,indices=sd,min_only=True,limit=LASH+0.4,return_predecessors=True); wm=np.zeros(len(V)); wm[sd]=w; fin=np.flatnonzero(np.isfinite(dd)); s=np.full(len(V),np.nan); gg=wm[srcs[fin]]-dd[fin]; gg=np.minimum(gg,tl.query(pv[fin])[0]-tu.query(pv[fin])[0])
        W=S.coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(len(V),)*2).tocsr()[fin][:,fin]; W=S.diags(1/np.maximum(np.asarray(W.sum(1)).ravel(),1))@W; fx=np.isin(fin,sd); g0=gg.copy()
        for _ in range(10): gg=W@gg; gg[fx]=g0[fx]
        s[fin]=gg; V,F,A_,n=CC.split(V,F,s,[L,EYE]+X); L,EYE,X=A_[0],A_[1],list(A_[2:]); C=V[F].mean(1)
        # sample the field again on the new faces: nearest old vertex field by interpolation through the face corners
        fld=np.full(len(V),-1.0); fld[fin]=gg; fld[len(s):]=0.0; nf=(EYE==0)&(fld[F].mean(1)>0)&(np.abs(uv(k,C)[0])<np.array((4.2,2.2))).all(1); L[nf]=1; A,B=adj(F); print("   lash mm2",area(V,F)[nf].sum().round(2))
np.savez(dst,v=V,f=F,l=L,eye=EYE,**dict(zip(ex,X)))
import trimesh; t=trimesh.Trimesh(V,F,process=False); print(dst,"watertight",t.is_watertight,t.body_count)

"""trace tools: polygons in a camera view (screen mm from a centre, numbers read off gz.py) cut into the mesh and painted.  M = Mesh(npz); M.poly(...)"""
import sys,numpy as np,cv2; R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=["leak",R+"/projects/saint_serpent_throne/color_v3/work/tools",R+"/projects/saint_serpent_throne/color_v3/work",R+"/projects/saint_serpent_throne/color_v3/work/edge",R,R+"/scripts",R+"/scripts/auto",R+"/scripts/qa"]
from scipy import ndimage as ndi; from scipy.interpolate import splprep,splev
from qa_az import render as RD; from pipeline.conforming_cut import split; import edge_cut as EC; from comp import adj,comps,area
class Mesh:
    def __init__(s,p):
        z=np.load(p); s.V=z["v"].astype(float); s.F=z["f"].astype(np.int64); s.L=z["l"].astype(np.int16).copy(); s.cap=z["cap"].copy(); s.p=(z["protect"].astype(bool).copy() if "protect" in z else np.zeros(len(s.F),bool)); s.t=np.zeros(len(s.F),bool)
    def cut(s,sv): s.V,s.F,(s.L,s.cap,s.p,s.t),*_=split(s.V,s.F,sv,[s.L,s.cap,s.p,s.t])
    C=property(lambda s:s.V[s.F].mean(1)); A=property(lambda s:area(s.V,s.F))
    def nrm(s): n=np.cross(s.V[s.F[:,1]]-s.V[s.F[:,0]],s.V[s.F[:,2]]-s.V[s.F[:,0]]); return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
    def poly(s,view,P,frm,to,dep=.6,ppm=40,sm=.06,curve=False,lock=False,box=None,grow=0.,clip=None):
        c=np.array(view[:3],float); yaw,el=view[3],(view[4] if len(view)>4 else 0); P=np.array(P,float)
        if curve: tck,_=splprep(np.r_[P,P[:1]].T,s=0.002*len(P),per=1); P=np.array(splev(np.linspace(0,1,600),tck)).T
        hw=np.abs(P).max()+1; ids,f=RD.ortho(RD.EmbreeIds(s.V,s.F),None,RD.view_dir(yaw,el),c,hw,hw,ppm); ok=ids>=0; i0=np.clip(ids,0,None); d=np.where(ok,(s.V[s.F[i0]].mean(2)-c)@f["d"],99); d=ndi.median_filter(d,5)
        m=np.zeros(ids.shape,"u1"); cv2.fillPoly(m,[np.c_[(P[:,0]+hw)*ppm,(hw-P[:,1])*ppm].round().astype(np.int32)],1); m=m>0; sd=ndi.gaussian_filter((ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m))/ppm,sm*ppm)+grow
        if clip is not None:
            m=np.zeros(ids.shape,'u1'); Q=np.array(clip,float); cv2.fillPoly(m,[np.c_[(Q[:,0]+hw)*ppm,(hw-Q[:,1])*ppm].round().astype(np.int32)],1); m=m>0; sd=np.minimum(sd,(ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m))/ppm)
        def fld(X):
            xy=RD.project(f,X); v=ndi.map_coordinates(sd,[xy[:,1],xy[:,0]],order=1,cval=-9); v[np.abs((X-c)@f["d"]-ndi.map_coordinates(d,[xy[:,1],xy[:,0]],order=0,cval=-99))>dep]=-9; return v
        near=lambda X:np.linalg.norm((X-c)-((X-c)@f["d"])[:,None]*f["d"],axis=1)<hw*1.5
        sv=np.full(len(s.V),np.nan); m=near(s.V); t=fld(s.V[m]); t[np.abs(t)>.4]=np.nan; sv[m]=t; s.cut(sv); C=s.C; i=np.flatnonzero(near(C)); w=i[(fld(C[i])>0)&np.isin(s.L[i],frm)]
        if box is not None: w=w[box(C[w])]
        a=s.A[w].sum(); s.L[w]=to; 
        if lock: s.t[w]=True
        print("poly",view,frm,"->",to,"mm2",round(a,2))
    def field(s,fn,zone):
        sv=np.full(len(s.V),np.nan); m=zone(s.V); t=fn(s.V[m]); t[np.abs(t)>.4]=np.nan; sv[m]=t; s.cut(sv)
    def smooth(s,zone,sig,dr,pairs=None,tag=""):
        n=len(s.F); s.V,s.F,s.L,p=EC.cut_region(s.V,s.F,s.L,zone(s),sigma=sig,drift=dr,band=max(.8,2.6*sig),crease_deg=181.,valley_k0=0,**({"pairs":pairs} if pairs else {})); s.cap=s.cap[p]; s.p=s.p[p]; s.t=s.t[p]; print("smooth",tag,n,"->",len(s.F))
    def specks(s,mn,labs=None,zone=None):
        a,b=adj(s.V,s.F); A=s.A
        for _ in range(6):
            from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc_
            k=s.L[a]==s.L[b]; n,c=cc_(coo_matrix((np.ones(k.sum()),(a[k],b[k])),shape=(len(s.F),)*2),directed=False); ar=np.bincount(c,A); m=ar[c]<mn
            if labs: m&=np.isin(s.L,labs)
            if zone is not None: m&=zone(s.C)
            if not m.any(): break
            q=s.L[a]!=s.L[b]; B=np.zeros((n,12)); ln=1; np.add.at(B,(c[a[q]],s.L[b[q]]),ln); np.add.at(B,(c[b[q]],s.L[a[q]]),ln); print("specks mm2",A[m].sum().round(2),"n",len(np.unique(c[m]))); s.L[m]=B.argmax(1)[c][m]
    def save(s,p):
        fa=np.sort(np.r_[s.F[:,[0,1]],s.F[:,[1,2]],s.F[:,[2,0]]],1); _,n=np.unique(fa[:,0]*len(s.V)+fa[:,1],return_counts=True); print(p,"faces",len(s.F),"open",(n==1).sum(),"non-manifold",(n>2).sum()); np.savez(p,v=s.V,f=s.F.astype(np.int32),l=s.L,cap=s.cap,protect=s.p)

def brow(M,view,P,g=.45,dep=1.,clip=None):
    M.poly(view,P,[1],0,dep,curve=True,grow=g,clip=clip); M.poly(view,P,[0],1,dep,curve=True)
def patch(M,frm,x,to,mx=9.):
    """recolour the whole small patch (label frm, not glue) nearest to x"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
    a,b=adj(M.V,M.F); ok=(M.L==frm)&(M.cap==0); k=ok[a]&ok[b]; n,c=cc(coo_matrix((np.ones(k.sum()),(a[k],b[k])),shape=(len(M.F),)*2),directed=False); A=M.A; w=np.flatnonzero(ok); ar=np.bincount(c,A); w=w[ar[c[w]]<mx]
    i=w[np.linalg.norm(M.C[w]-np.array(x),axis=1).argmin()]; m=c==c[i]; print("patch",frm,"->",to,x,"mm2",round(A[m].sum(),2),"off",round(float(np.linalg.norm(M.C[i]-np.array(x))),2)); M.L[m]=to
def capfill(M,small=1.2):
    """glue faces take the colour of the part's own surface beside them (walked over the mesh from the rim): no line when the joint opens a hair"""
    from scipy.sparse import coo_matrix,csr_matrix; from scipy.sparse.csgraph import connected_components as cc,dijkstra
    a,b=adj(M.V,M.F); n0=len(M.F); A=M.A; C=M.C
    for _ in range(3):      # crumbs of another colour on the rim first
        k=(M.L[a]==M.L[b])&((M.cap[a]>0)==(M.cap[b]>0)); n,c=cc(coo_matrix((np.ones(k.sum()),(a[k],b[k])),shape=(n0,)*2),directed=False); ar=np.bincount(c,A); cp=np.bincount(c,M.cap>0)>0; t=np.zeros(n,bool); B=np.zeros((n,12)); q=c[a]!=c[b]
        for x,y in ((a[q],b[q]),(b[q],a[q])): o=M.cap[y]>0; t[c[x[o]]]=True; np.add.at(B,(c[x[~o]],M.L[y[~o]]),1)
        m=(ar<small)&~cp&t&(B.sum(1)>0); M.L[m[c]]=B.argmax(1)[c][m[c]]; print("rim crumbs",int(m.sum()),round(float(ar[m].sum()),2))
    d=np.linalg.norm(C[a]-C[b],axis=1)+1e-4; G=csr_matrix((np.r_[d,d],(np.r_[a,b],np.r_[b,a])),shape=(n0,)*2); w=M.cap>0; rim=np.unique(np.r_[a[~w[a]&w[b]],b[~w[b]&w[a]]]); _,_,src=dijkstra(G,indices=rim,min_only=True,return_predecessors=True); o=w&(src>=0); new=M.L.copy(); new[o]=M.L[src[o]]; print("glue faces recoloured mm2",round(A[new!=M.L].sum(),1),"not reached",int((w&(src<0)).sum())); M.L=new

"""dad's sleeve hem finished over the joint with mom's arm (seam was in open view): slab joined to dad, same slab + 0.12 mm taken out of mom"""
import sys,numpy as np; from scipy import ndimage as ndi; from scipy.spatial import cKDTree; import cv2
sys.path.insert(0,"leak"); R="C:/Users/tejas/Documents/figurines"; from tr import *; sys.path[:0]=[R+"/projects/couple_green_saree/color_v8/ready/glasses"]
import fragile_fix as FX, manifold3d as mf
d=np.load("leak/dad_a.npz"); m=np.load("leak/mom_b.npz"); VX=.04; FX.VX=VX; cx,cz=5.5,88.; h=3.2; n=int(2*h/VX); X=cx-h+np.arange(n)*VX; Z=cz-h+np.arange(n)*VX
def front(z):
    s=RD.EmbreeIds(z["v"].astype(float),z["f"].astype(np.int64)); import raycam; sc=raycam.scene_of(z["v"],z["f"].astype(np.int64)); xx,zz=np.meshgrid(X,Z,indexing="ij"); P=np.c_[xx.ravel(),np.full(xx.size,-40.),zz.ravel()].astype(np.float32); r=sc.run(P,np.repeat(np.float32([[0,1,0]]),len(P),0),output=1); return np.where(r["geomID"]>=0,-40+r["tfar"],99.).reshape(xx.shape)
yd,ym=front(d),front(m); xx,zz=np.meshgrid(X-cx,Z-cz,indexing="ij")
Q=np.array([(-1.15,-1.0),(-.45,-1.12),(.25,-1.02),(.85,-.8),(1.35,-.45),(1.62,.05),(1.66,.6),(1.55,1.2),(1.0,1.35),(0,1.35),(-.8,1.1),(-1.2,0)]); tck,_=splprep(np.r_[Q,Q[:1]].T,s=.01,per=1); Q=np.array(splev(np.linspace(0,1,400),tck)).T
msk=np.zeros(xx.shape,"u1"); cv2.fillPoly(msk,[np.c_[(Q[:,1]+h)/VX,(Q[:,0]+h)/VX].round().astype(np.int32)],1); msk=msk>0
fitm=(yd<9)&(yd<ym)&(xx<.2)&(xx>-2.6)&(zz>-1.5)&~((xx>-.75)&(zz<1.15)); fitm|=(yd<9)&(yd<ym)&(zz>1.2)&(xx<1.2)&(xx>-1)
A=lambda x,z:np.stack([np.ones_like(x),x,z,x*x,x*z,z*z],-1); co,*_=np.linalg.lstsq(A(xx[fitm],zz[fitm]),yd[fitm],rcond=None); yf=A(xx,zz)@co; print("sleeve fit rms",round(float(np.std(yf[fitm]-yd[fitm])),3))
vis=np.minimum(yd,ym); yf=np.minimum(yf,np.where(vis<50,ndi.gaussian_filter(np.where(vis<50,vis,yf),2)-.12,yf)); yf=ndi.gaussian_filter(yf,5); e=ndi.distance_transform_edt(msk)*VX; rd=.3; yf=yf+np.where(e<rd,rd-np.sqrt(np.clip(rd**2-(rd-e)**2,0,None)),0)
print("slab front y",np.round(np.percentile(yf[msk],[5,50,95]),2),"stands out of what was seen",np.round(np.percentile((vis-yf)[msk&(vis<50)],[5,50,95]),2))
TH=1.4; Y=np.arange(yf[msk].min()-.3,yf[msk].max()+TH+.3,VX); ax=(np.array([1.,0,0]),np.array([0,0,1.]),np.array([0,1.,0]))
mesh=lambda g:FX._mesh_fill((ndi.distance_transform_edt(~msk)*VX<=g)[...,None]&(Y>=yf[...,None]-g)&(Y<=yf[...,None]+TH+g),np.array([X[0],Z[0],0])[[0,2,1]]*[1,0,1]+np.array([0,Y[0],0]),ax,sigma=1.2)
org=np.array([X[0],Y[0],Z[0]])
def mesh(g):
    k=ndi.distance_transform_edt(~msk)*VX<=g; y=yf if g==0 else ndi.minimum_filter(np.where(msk,yf,99),int(2*np.ceil(g/VX)+3)); return FX._mesh_fill(k[...,None]&(Y>=y[...,None]-g)&(Y<=np.where(msk,yf,y)[...,None]+TH+g),org,ax,sigma=1.2)
def fin(V,F,L,cap,p):
    fa=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); _,k=np.unique(fa[:,0]*len(V)+fa[:,1],return_counts=True); print(p,"faces",len(F),"open",(k==1).sum(),"nonman",(k>2).sum(),"cap",cap.sum()); np.savez(p,v=V,f=F.astype(np.int32),l=L.astype(np.int16),cap=cap)
Wv,ff=mesh(0); V,F,L,ex=FX._union(d["v"].astype(float),d["f"].astype(np.int64),d["l"].astype(np.int64),{"c":d["cap"]>0},Wv,ff,3,print); fin(np.asarray(V),np.asarray(F),np.asarray(L),ex["c"],"leak/dad_h.npz")
Wv,ff=mesh(.12); e1=Wv[ff[:,1]]-Wv[ff[:,0]]; e2=Wv[ff[:,2]]-Wv[ff[:,0]]
if np.einsum("ij,ij->i",Wv[ff[:,0]]-Wv.mean(0),np.cross(e1,e2)).sum()<0: ff=ff[:,::-1]
cut=mf.Manifold(mf.Mesh(vert_properties=Wv.astype(np.float32),tri_verts=ff.astype(np.uint32))); cut=max(cut.decompose(),key=lambda p:p.volume()).as_original(); mo=mf.Manifold(mf.Mesh(vert_properties=m["v"].astype(np.float32),tri_verts=m["f"].astype(np.uint32),face_id=np.arange(len(m["f"]),dtype=np.uint32)))
o=mo-cut; pc=o.decompose(); print("mom bodies",[round(p.volume(),3) for p in pc][:6]); o=max(pc,key=lambda p:p.volume()); g=o.to_mesh(); F=np.asarray(g.tri_verts).astype(np.int64); V=np.asarray(g.vert_properties)[:,:3].astype(float); tr_=np.searchsorted(np.asarray(g.run_index)[1:],np.arange(len(F))*3,side="right"); own=np.asarray(g.run_original_id)[tr_]!=cut.original_id(); fid=np.asarray(g.face_id); L=np.zeros(len(F),int); cap=np.ones(len(F),bool); L[own]=m["l"][fid[own]]; cap[own]=m["cap"][fid[own]]>0; print("mom volume",round(mo.volume(),2),"->",round(o.volume(),2))
np.savez("leak/mom_t.npz",v=V,f=F.astype(np.int32),l=L.astype(np.int16),cap=cap); M=Mesh("leak/mom_t.npz"); patch(M,0,(32.4,-14.5,109.7),1); M.specks(.15); M.save("leak/mom_h.npz")

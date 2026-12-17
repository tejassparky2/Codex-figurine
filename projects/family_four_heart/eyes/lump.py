"""boy: the hidden join between the glasses arm and the temple (ready/s6_glasses.py) poked into the lens opening: take away everything that shows through the opening, back to the old skin (ready/g1.npz); the join behind the rim stays.
lump.py IN OUT"""
import sys; R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/scripts",R+"/projects/couple_green_saree/color_v8/ready/glasses"]
import numpy as np,raycam,cv2,manifold3d as mf; from scipy import ndimage as ndi; from scipy.spatial import cKDTree
REC=float(sys.argv[3]) if len(sys.argv)>3 else .1
z=np.load(sys.argv[1]); V,F,L,cap=z["v"].astype("f4"),z["f"].astype(np.int64),z["l"].astype(int),z["cap"].astype(bool); g=np.load("ready/g1.npz"); GV,GF=g["v"].astype("f4"),g["f"].astype(np.int64)
px=.02; X=np.arange(-27.35,-25.4,px); Zz=np.arange(86.8,91,px); xx,zz=np.meshgrid(X,Zz); P=np.c_[xx.ravel(),np.full(xx.size,-40.),zz.ravel()].astype("f4")
def dep(V,F):
    r=raycam.scene_of(V,F).run(P,np.repeat(np.float32([[0,1,0]]),len(P),0),output=1); return (r["tfar"]-40).reshape(xx.shape),r["primID"].astype(np.int64).reshape(xx.shape)
a,p=dep(V,F); b,_=dep(GV,GF); m=(b-a>.06)&(L[np.clip(p,0,None)]!=6)&(a>-15.4); m=ndi.binary_closing(m,iterations=3); lb,_=ndi.label(m); m=lb==np.bincount(lb[m]).argmax(); m=ndi.binary_fill_holes(m); ii=np.argwhere(m)
print("lump seen in the lens mm2",round(m.sum()*px**2,2),"x",X[ii[:,1].min()].round(2),X[ii[:,1].max()].round(2),"z",Zz[ii[:,0].min()].round(2),Zz[ii[:,0].max()].round(2),"front y",a[m].min().round(2),"stands proud mm",np.percentile((b-a)[m],[50,95]).round(2))
def prism(m,y0,y1):
    m=ndi.gaussian_filter(np.pad(m,20).astype(float),1.5)>.5; cs,_=cv2.findContours(m.astype("u1"),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); c=max(cs,key=cv2.contourArea)[:,0].astype(float)-20; c=np.c_[ndi.gaussian_filter1d(c[:,0],3,mode="wrap"),ndi.gaussian_filter1d(c[:,1],3,mode="wrap")][::4]; Q=np.c_[X[0]+c[:,0]*px,Zz[0]+c[:,1]*px]
    A=mf.CrossSection([Q]).extrude(y1-y0); A=A if A.volume()>0 else mf.CrossSection([Q[::-1]]).extrude(y1-y0); return A.transform(np.array([[1,0,0,0],[0,0,-1,y1],[0,1,0,0]],float))      # (x,z,h) -> (x, y1-h, z)
grow=ndi.binary_dilation(m,iterations=2); right=grow.copy()
for k in range(1,int(REC/px)+1): right[:,k:]|=grow[:,:-k]
tool=prism(ndi.binary_dilation(m,iterations=2)&((L[np.clip(p,0,None)]!=6)|m),-20,-8)+prism(right,-14.35,-8)
tool=tool-mf.Manifold(mf.Mesh(vert_properties=GV,tri_verts=GF.astype("u4"))); tool=max(tool.decompose(),key=lambda t:t.volume() if t.bounding_box()[1]<99 else 0); tool=tool.as_original(); t=tool.original_id()
B=mf.Manifold(mf.Mesh(vert_properties=V,tri_verts=F.astype("u4"),face_id=np.arange(len(F),dtype="u4"))); O=B-tool; D=O.decompose(); print("volume",round(B.volume(),2),"->",round(O.volume(),2),"bodies",len(D),[round(q.volume(),4) for q in D][:6]); O=max(D,key=lambda q:q.volume())
g=O.to_mesh(); V2=np.asarray(g.vert_properties)[:,:3].astype(float); F2=np.asarray(g.tri_verts).astype(np.int64); run=np.searchsorted(np.asarray(g.run_index)[1:],np.arange(len(F2))*3,side="right"); new=np.asarray(g.run_original_id)[run]==t; fid=np.asarray(g.face_id); L2=np.zeros(len(F2),int); L2[~new]=L[fid[~new]]; c2=np.zeros(len(F2),bool); c2[~new]=cap[fid[~new]]
import trimesh
C=V2[F2].mean(1); n=np.flatnonzero(new); d=trimesh.proximity.closest_point(trimesh.Trimesh(GV,GF,process=False),C[n])[1]; L2[n]=0; A=np.linalg.norm(np.cross(V2[F2[:,1]]-V2[F2[:,0]],V2[F2[:,2]]-V2[F2[:,0]]),axis=1)/2; print("new faces",len(n),"skin mm2",A[n[d<.02]].sum().round(2),"cut wall mm2",A[n[d>=.02]].sum().round(2))
e=np.sort(np.r_[F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,0]]],1); _,k=np.unique(e[:,0]*len(V2)+e[:,1],return_counts=True); print("faces",len(F),"->",len(F2),"open",(k==1).sum(),"non-manifold",(k>2).sum(),"glue",cap.sum(),c2.sum())
np.savez(sys.argv[2],v=V2,f=F2.astype(np.int32),l=L2.astype(np.int16),cap=c2)
# the arm's inner side (faces the temple) was painted skin while it showed in the lens: now it is arm again
N=np.cross(V2[F2[:,1]]-V2[F2[:,0]],V2[F2[:,2]]-V2[F2[:,0]]); N/=np.maximum(np.linalg.norm(N,axis=1),1e-12)[:,None]; q=(L2==0)&((N[:,0]<-.5)|((N[:,1]<-.8)&(C[:,0]>-26.4)&(C[:,1]<-12)))&(C[:,0]>-27.2)&(C[:,0]<-25)&(C[:,1]>-15.6)&(C[:,1]<-8.5)&(C[:,2]>87.6)&(C[:,2]<90.3); L2[q]=6; print("arm inner side blue mm2",A[q].sum().round(2))
np.savez(sys.argv[2],v=V2,f=F2.astype(np.int32),l=L2.astype(np.int16),cap=c2)
def join(V,F):
    sc=raycam.scene_of(V.astype("f4"),F); Y=np.arange(-16,-8,.05); Z=np.arange(86.5,91,.05); yy,zzz=np.meshgrid(Y,Z,indexing="ij"); Q=np.c_[np.full(yy.size,-15.),yy.ravel(),zzz.ravel()].astype("f4"); d=np.repeat(np.float32([[-1,0,0]]),len(Q),0); r=sc.run(Q,d,output=1); h=r["geomID"]>=0; x1=-15-r["tfar"]; Q[:,0]=x1-1e-3; r=sc.run(Q,d,output=1); x2=x1-r["tfar"]; return h&(x1<-24.3)&(x1>-25.8)&(x2<-30),yy.ravel()
for nm,(v,f) in (("no join (g1)",(GV,GF)),("before",(V,F)),("now",(V2,F2))):
    j,y=join(v,f); print(nm,"arm joined to the temple mm2",round(j.sum()*.0025,2),"from y",y[j].min().round(1) if j.any() else "-","to",y[j].max().round(1) if j.any() else "-")
from lash import Mesh
M=Mesh(sys.argv[2]); M.specks(.25,zone=lambda C:(np.abs(C[:,0]+26)<2.5)&(C[:,1]<-7)&(np.abs(C[:,2]-89)<2.5)); M.save(sys.argv[2])

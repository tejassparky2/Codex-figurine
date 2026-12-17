"""make a thin part stronger from BEHIND only, inside its own front outline (front at yaw 0 unchanged).
back.py IN OUT LAB TOTAL JOIN x0,x1,z0,z1,y0,y1 ...   TOTAL = wanted depth mm; JOIN = also close the gap to the body behind when it is below this"""
import sys,numpy as np; from scipy import ndimage; from scipy.spatial import cKDTree
R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/scripts",R+"/projects/couple_green_saree/color_v8/ready/glasses"]
import raycam, fragile_fix as FX
z=np.load(sys.argv[1]); V,F,L=z["v"].astype(float),z["f"].astype(np.int64),z["l"].astype(np.int64).copy(); cap0=z["cap"]>0; C0=V[F][cap0].mean(1); LB=int(sys.argv[3]); TOT,JOIN=map(float,sys.argv[4:6]); VX=.05; FX.VX=VX; import os; SG=float(os.environ.get("SG","3"))
def cast(s,p,d):
    r=s.run(p.astype(np.float32),np.repeat(np.float32([d]),len(p),0),output=1); return r["geomID"]>=0,r["tfar"].astype(float),r["primID"].astype(np.int64)
for a in sys.argv[6:]:
    x0,x1,z0,z1,y0,y1=map(float,a.split(",")); sc=raycam.scene_of(V,F); X=np.arange(x0,x1,VX); Z=np.arange(z0,z1,VX); xx,zz=np.meshgrid(X,Z,indexing="ij"); Y0=-40.; P=np.c_[xx.ravel(),np.full(xx.size,Y0),zz.ravel()]; d=[0,1,0]
    h,t1,p=cast(sc,P,d); yf=Y0+t1; ok=h&(L[np.clip(p,0,None)]==LB)&(yf>y0)&(yf<y1)
    Q=P.copy(); Q[:,1]+=t1+1e-3; h2,t2,_=cast(sc,Q,d); Q[:,1]+=t2+1e-3; h3,t3,p3=cast(sc,Q,d); S=xx.shape
    ok=(ok&h2&(t2<TOT)).reshape(S); m=ndimage.binary_erosion(ndimage.binary_opening(ok,iterations=2),iterations=1)      # 0.05 mm inside its own outline
    back=(yf+t2).reshape(S); front=yf.reshape(S); gap=np.where(h3,t3,9.).reshape(S); w=np.clip(ndimage.gaussian_filter(m.astype(float),1.5)*1.0,0,1)
    want=np.maximum(TOT-(back-front),0); G=lambda q:ndimage.gaussian_filter(np.where(m,q,0),SG)/np.maximum(ndimage.gaussian_filter(m.astype(float),SG),1e-3)
    r=np.minimum.reduce([np.minimum((zz-z0)/.8,1),np.minimum((z1-zz)/.8,1)]); r=np.clip(r,0,1)      # ease in and out along the part
    add=np.where(gap<JOIN,gap+.35,np.minimum(G(want)*r,np.maximum(gap-.35,0)))
    if SG>5: nb=np.maximum(G(back+add),back+.02); nb=np.where(gap<9,np.minimum(nb,back+np.maximum(gap-.3,.02)),nb); add=(nb-back)*np.clip(r*2,0,1)
    lo,hi=back[m].min()-.5,(back+add)[m].max()+.3; Y=np.arange(lo,hi,VX); fill=m[...,None]&(Y>=back[...,None]-.35)&(Y<=(back+add)[...,None]); fill=np.pad(fill,((3,3),(3,3),(0,0)))
    Wv,ff=FX._mesh_fill(fill,np.array([X[0]-3*VX,Y[0],Z[0]-3*VX]),(np.array([1.,0,0]),np.array([0,0,1.]),np.array([0,1.,0])),sigma=1.0)
    print(a,"area",round(m.sum()*VX**2,2),"depth",np.round(np.percentile((back-front)[m],[10,50,90]),2),"->",np.round(np.percentile((back-front+add)[m],[10,50,90]),2),"joined share",round(float((gap[m]<JOIN).mean()),2),"gap",np.round(np.percentile(gap[m],[10,50,90]),2))
    V,F,L,_=FX._union(V,F,L,{},Wv,ff,LB,print); V=np.asarray(V).astype(float); F=np.asarray(F).astype(np.int64); L=np.asarray(L).astype(np.int64)
cap=cKDTree(C0).query(V[F].mean(1))[0]<1e-5; print("glue faces",cap0.sum(),cap.sum())
fa=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); _,n=np.unique(fa[:,0]*len(V)+fa[:,1],return_counts=True); print("open",(n==1).sum(),"nonman",(n>2).sum())
np.savez(sys.argv[2],v=V,f=F.astype(np.int32),l=L.astype(np.int16),cap=cap)

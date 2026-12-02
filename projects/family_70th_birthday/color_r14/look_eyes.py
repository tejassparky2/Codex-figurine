import numpy as np, cv2, sys
import geo, rt
V,F,L,par=geo.load()
per=geo.person_of(par)
frame=np.zeros(len(F),bool)
for nm in ("grandpa","grandma","boy"):
    fo=np.load(geo.C/"views"/f"frame_object_{nm}.npy"); print(nm,fo.shape,fo.dtype,fo.sum() if fo.dtype==bool else len(fo))
    frame|= (fo[par] if fo.dtype==bool else np.isin(par,fo))
np.save("frame_final.npy",frame)
sc=rt.Scene(V=V,F=F,L=L)
G=np.where(frame,4,0)
sg=rt.Scene(V=V,F=F,L=G)
N,A=geo.normals(V,F); cen=V[F].mean(1)
out={}
tiles=[]
for nm,(ex,ez) in geo.EYES:
    ids,cam=sc.ids((ex,-15,ez),6,0,0,300)
    # hide frame: use nearest non-frame
    vis=ids[ids>=0]; vis=vis[~frame[vis]]
    m=np.zeros(len(F),bool); m[vis]=True
    cc=cen[vis]; d=np.hypot(cc[:,0]-ex,cc[:,2]-ez)
    y=np.median(cc[d<1.0,1]) if (d<1).any() else np.median(cc[:,1])
    n=(N[vis]*A[vis,None])[d<5].sum(0); n/=np.linalg.norm(n)
    out[nm]=dict(c=[ex,float(y),ez],n=n.tolist())
    print(nm,out[nm])
    yaw=np.degrees(np.arctan2(-n[0],-n[1])); el=np.degrees(np.arcsin(n[2]))
    a,_=sc.shot((ex,y,ez),7,-yaw*0+0,0,500); b,_=sg.shot((ex,y,ez),7,0,0,500)
    tiles+= [rt.label(a,nm), b]
import json; json.dump(out,open("eye_pos.json","w"),indent=1)
cv2.imwrite("base/eyes_grey.jpg",rt.grid(tiles,4),[cv2.IMWRITE_JPEG_QUALITY,92])

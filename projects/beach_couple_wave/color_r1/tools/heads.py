"""head frames from the texture irises + mouth (x right, -y out of the face, z up, origin between the eyes).  heads.py measure | heads.py to|back NAME IN OUT"""
import sys, json, os, numpy as np; from common import *
FJ=J+"/color_r1/frames.json"
SEED=dict(her=((-6.0,83.5),(3.1,85.9),(-.7,77.1)),his=((15.6,101.),(25.9,100.4),(19.2,92.8)))
def fr(n):
    d=json.load(open(FJ))[n]; return np.array(d["o"]),np.array(d["M"])
if __name__=="__main__":
    if sys.argv[1]=="measure":
        from qa_az import render as RD; import cv2; from scipy import ndimage as ndi
        z=np.load(J+"/intake/mesh.npz"); V=z["v"].astype(float); F=z["f"].astype(np.int64); rgb=z["rgb"][F].astype(float).mean(1); out={}; PPM=40
        for n,S in SEED.items():
            c=np.array([np.mean([s[0] for s in S]),0,np.mean([s[1] for s in S])]); o=None
            yaw=0.; el=0.
            for it in range(5):
                ids,f0=RD.ortho(RD.EmbreeIds(V,F),None,RD.view_dir(yaw,el),c,13,13,PPM); ok=ids>=0; P=V[F[np.clip(ids,0,None)]].mean(2); T=rgb[np.clip(ids,0,None)]; T[~ok]=255
                wh=(T.min(-1)>175); p=[]
                for k,s in enumerate(S):
                    q=s if it==0 else (o3[k][0],o3[k][2]); d=np.hypot(P[...,0]-q[0],P[...,2]-q[1])
                    m=ok&(d<(2.6 if k<2 else 3.2))&((T.max(-1)<110) if k<2 else wh); lb,_=ndi.label(m); i=np.bincount(lb[m]).argmax(); p.append(P[lb==i].mean(0))
                o3=p; r=p[1]-p[0]; r/=np.linalg.norm(r); mid=(p[0]+p[1])/2; u=mid-p[2]; u-=u@r*r; u/=np.linalg.norm(u); nn=np.cross(r,u); c=(mid*2+p[2])/3; yaw=np.degrees(np.arctan2(nn[0],-nn[1])); el=np.degrees(np.arcsin(nn[2]))
            print(n,"iris",p[0].round(2),p[1].round(2),"mouth",p[2].round(2),"yaw %.1f el %.1f roll %.1f"%(yaw,el,np.degrees(np.arcsin(r[2]))),"eye distance",np.linalg.norm(p[1]-p[0]).round(2)); out[n]=dict(o=mid.tolist(),M=np.stack([r,-nn,u]).tolist())
        json.dump(out,open(FJ,"w"),indent=1)
    else:
        o,M=fr(sys.argv[2]); z=np.load(sys.argv[3]); D={k:z[k] for k in z.files}; v=D["v"].astype(float); D["v"]=(v-o)@M.T if sys.argv[1]=="to" else v@M+o; np.savez(sys.argv[4],**D)

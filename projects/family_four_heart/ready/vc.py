"""colour look at one part: vc.py PART.npz OUT.jpg x,y,z,half,yaw[,el] ...   (glue faces magenta with --cap)"""
import sys; sys.path.insert(0,"projects/family_four_heart/color_r1/tools"); from common import *; import numpy as np, cv2, rv
C=["#E6BAA8","#202020","#F2F2F0","#6B4A35","#F08030","#C03028","#2F5FA8","#CDB08A","#5E7FA6","#8A8F96","#EFA3B8","#FF00FF"]
cap="--cap" in sys.argv; A=[a for a in sys.argv[3:] if a!="--cap"]; z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(int).copy()
if cap: L[z["cap"].astype(bool)&(V[F][:,:,2].max(1)>V[:,2].min()+.05)]=11
g=rv.Look(V,F,L,C); o=[]
for a in A:
    q=list(map(float,a.split(","))); im=np.asarray(g.shot(np.array(q[:3]),q[3],q[4],q[5] if len(q)>5 else 0,900,mode="lit")[0])[...,:3].copy(); cv2.putText(im,a,(8,24),0,.7,(0,0,0),2); o.append(im)
while len(o)%4: o.append(np.full_like(o[0],255))
cv2.imwrite(sys.argv[2],np.vstack([np.hstack(o[i:i+4]) for i in range(0,len(o),4)])[...,::-1])

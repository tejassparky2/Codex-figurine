"""look at the person map: vp.py IN.npz P.npy OUT.jpg name,x,z,half,yaw[,el] ... (clay tinted per person)"""
import sys; sys.path.insert(0,"projects/family_four_heart/color_r1/tools"); from common import *; import numpy as np, cv2, rv
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); g=rv.Look(V,F,np.load(sys.argv[2]).astype(int),["#E8A030","#7FA8D8","#E07070","#80C080"]); o=[]
for a in sys.argv[4:]:
    n,*q=a.split(","); x,q_,hw,yw=map(float,q[:4]); el=float(q[4]) if len(q)>4 else 0; im=np.asarray(g.shot(np.array(HD[n],float)+[x,0,q_],hw,yw,el,900,mode="lit")[0])[...,:3].copy(); cv2.putText(im,a,(8,24),0,.7,(0,0,0),2); o.append(im)
while len(o)%4: o.append(np.full_like(o[0],255))
cv2.imwrite(sys.argv[3],np.vstack([np.hstack(o[i:i+4]) for i in range(0,len(o),4)])[...,::-1])

"""clay + texture of each face from the front with a 2 mm grid in head coordinates (x-cx, z-cz), to read the eye centres"""
import sys, numpy as np, cv2; from common import *; import rv
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); g=rv.Look(V,F,np.zeros(len(F),int),["#C8C8C8"]); o=[]; px=1000; hw=11
for n,c in HD.items():
    for im in (np.asarray(g.shot(np.array(c,float),hw,0,0,px,mode="lit")[0].convert("RGB") if hasattr(g.shot(np.array(c,float),hw,0,0,px,mode="lit")[0],"convert") else g.shot(np.array(c,float),hw,0,0,px,mode="lit")[0]).copy(),np.asarray(rv.tex_shot(g,z["frgb"].astype(float),np.array(c,float),hw,0,0,px)[0]).copy()):
        for t in range(-10,11,2):
            p=int((t+hw)/(2*hw)*px); cv2.line(im,(p,0),(p,px),(255,0,0) if t==0 else (0,160,0),1); cv2.line(im,(0,px-p),(px,px-p),(255,0,0) if t==0 else (0,160,0),1); cv2.putText(im,str(t),(p+2,12),0,.5,(200,0,0),1); cv2.putText(im,str(t),(2,px-p-2),0,.5,(200,0,0),1)
        o.append(im[...,:3])
cv2.imwrite(sys.argv[2],np.vstack([np.hstack(o[:4]),np.hstack(o[4:])])[...,::-1])

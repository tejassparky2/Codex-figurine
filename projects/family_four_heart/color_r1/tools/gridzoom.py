"""clay | texture, zoomed, with a 1 mm grid in head coordinates. gridzoom.py IN OUT name,x,z,half,yaw ..."""
import os, sys, numpy as np, cv2; from common import *; import rv
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); g=rv.Look(V,F,np.zeros(len(F),int),["#C8C8C8"]); rows=[]; px=900; H[1]="#55555F"; lp=rv.Look(V,F,z["l"].astype(int),H)
for a in sys.argv[3:]:
    (n,x,q,hw,yw),el=a.split(",")[:5],float((a.split(",")+["0"])[5]) if a.count(",")>4 else 0.; x,q,hw,yw=map(float,(x,q,hw,yw)); c=np.array(HD[n],float)+[x,0,q]; o=[]
    for im in (g.shot(c,hw,yw,el,px,mode="lit")[0],(lp.shot(c,hw,yw,el,px,mode="lit")[0] if "PAINT" in os.environ else rv.tex_shot(g,z["frgb"].astype(float),c,hw,yw,el,px)[0])):
        im=np.asarray(im)[...,:3].copy()
        for t in np.arange(np.ceil(x-hw),x+hw):
            p=int((t-x+hw)/(2*hw)*px); cv2.line(im,(p,0),(p,px),(0,150,0),1); cv2.putText(im,f"{t:.0f}",(p+2,14),0,.5,(200,0,0),1)
        for t in np.arange(np.ceil(q-hw),q+hw):
            p=int((q+hw-t)/(2*hw)*px); cv2.line(im,(0,p),(px,p),(0,150,0),1); cv2.putText(im,f"{t:.0f}",(2,p-2),0,.5,(200,0,0),1)
        o.append(im)
    rows.append(np.hstack(o))
k=(len(rows)+1)//2; rows+= [np.full_like(rows[0],255)]*(2*k-len(rows)); cv2.imwrite(sys.argv[2],np.vstack([np.hstack(rows[2*i:2*i+2]) for i in range(k)])[...,::-1])

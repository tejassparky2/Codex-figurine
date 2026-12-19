"""clay | texture (or paint) of one head in its own frame with a 1 mm grid.  fgrid.py HEAD OUT x,z,half[,yaw,el] ...  [IN=final.npz -> paint]"""
import os,sys,numpy as np,cv2; from common import *; import rv; from heads import fr
n=sys.argv[1]; o,M=fr(n)
if "IN" in os.environ: z=np.load(os.environ["IN"]); V=z["v"].astype(float); F=z["f"].astype(np.int64); l=z["l"].astype(int)
else: z=np.load(J+"/intake/mesh.npz"); V=z["v"].astype(float); F=z["f"].astype(np.int64); l=None; T=z["rgb"][F].astype(float).mean(1)
V=(V-o)@M.T; k=(np.abs(V[F].mean(1))<26).all(1); F=F[k]; g=rv.Look(V,F,np.zeros(len(F),int),["#C8C8C8"]); lp=rv.Look(V,F,l[k],H) if l is not None else None; T=None if l is not None else T[k]; rows=[]; px=900
for a in sys.argv[3:]:
    a=list(map(float,a.split(",")))+[0,0]; x,q,hw,yw,el=a[:5]; c=np.array([x,0,q]); oo=[]
    for im in (g.shot(c,hw,yw,el,px,mode="lit")[0],lp.shot(c,hw,yw,el,px,mode="lit")[0] if lp else rv.tex_shot(g,T,c,hw,yw,el,px)[0]):
        im=np.asarray(im)[...,:3].copy().astype(np.uint8)
        if yw==0 and el==0:
            for t in np.arange(np.ceil(x-hw),x+hw): p=int((t-x+hw)/(2*hw)*px); cv2.line(im,(p,0),(p,px),(0,150,0),1); cv2.putText(im,f"{t:.0f}",(p+2,14),0,.5,(200,0,0),1)
            for t in np.arange(np.ceil(q-hw),q+hw): p=int((q+hw-t)/(2*hw)*px); cv2.line(im,(0,p),(px,p),(0,150,0),1); cv2.putText(im,f"{t:.0f}",(2,p-2),0,.5,(200,0,0),1)
        oo.append(im)
    rows.append(np.hstack(oo))
m=(len(rows)+1)//2; rows+=[np.full_like(rows[0],255)]*(2*m-len(rows)); cv2.imwrite(sys.argv[2],np.vstack([np.hstack(rows[2*i:2*i+2]) for i in range(m)])[...,::-1],[1,90])

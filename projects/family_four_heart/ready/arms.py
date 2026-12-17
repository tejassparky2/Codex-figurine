import sys,numpy as np; sys.path[:0]=["scripts","projects/couple_green_saree/color_v8/ready/glasses"]
import raycam; from scipy import ndimage
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"]; s=raycam.scene_of(V,F)
def cast(P,d): r=s.run(P.astype(np.float32),np.repeat(np.float32([d]),len(P),0),output=1); return r["geomID"]>=0,r["tfar"].astype(float),r["primID"].astype(np.int64)
for nm,x0,sg in (("left",-60,1),("right",-15,-1)):
    for y in np.arange(-17,-5,1.):
        Z=np.arange(84,97,.1); P=np.c_[np.full(len(Z),x0),np.full(len(Z),y),Z]; d=[sg,0,0]; h,t,p=cast(P,d); Q=P.copy(); Q[:,0]+=sg*(t+1e-3); h2,t2,_=cast(Q,d); Q[:,0]+=sg*(t2+1e-3); h3,t3,_=cast(Q,d); m=h&(L[p.clip(0)]==6)
        if m.sum()>3: print(nm,y,"height %.1f z %.1f x %.1f thick med %.2f section %.2f gap behind %.2f"%(m.sum()*.1,Z[m].mean(),(P[m,0]+sg*t[m]).mean(),np.median(t2[m]),(np.minimum(t2[m],6)*.1).sum(),np.median(np.where(h3,t3,9)[m])))

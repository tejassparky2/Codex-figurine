import sys,numpy as np
R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/scripts",R+"/projects/couple_green_saree/color_v8/ready/glasses"]
import raycam
from scipy import ndimage
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); sc=raycam.scene_of(V,F)
H=.06
def solid(P0,u,v,n,ru,rv_):
    # occupancy on plane P0+a*u+b*v by parity of rays along u
    b=np.arange(-rv_,rv_,H); a=np.arange(-ru,ru,H); out=np.zeros((len(a),len(b)),bool)
    O=P0+np.outer(b,v)-u*(ru+80); t=np.zeros(len(b)); cnt=[[] for _ in b]; live=np.arange(len(b)); Q=O.copy()
    for _ in range(60):
        r=sc.run(Q[live].astype(np.float32),np.repeat(np.float32([u]),len(live),0),output=1); h=r["geomID"]>=0
        live2=live[h]; 
        if not len(live2): break
        t[live2]+=r["tfar"][h]+1e-3
        for i in live2: cnt[i].append(t[i])
        Q[live2]=O[live2]+np.outer(t[live2],u); live=live2
    for i,c in enumerate(cnt):
        c=np.array(c)-(ru+80)
        for s,e in zip(c[::2],c[1::2]): out[(a>=s)&(a<=e),i]=True
    return a,b,ndimage.binary_closing(np.pad(out,2),iterations=1)[2:-2,2:-2]|out
def comp(P0,u,v,ru,rv_,tag):
    n=np.cross(u,v); a,b,o=solid(np.array(P0,float),np.array(u,float),np.array(v,float),n,ru,rv_); lb,k=ndimage.label(o)
    i0,j0=len(a)//2,len(b)//2; d=ndimage.distance_transform_edt(~o,return_indices=True); ii=d[1][:,i0,j0]; l=lb[tuple(ii)]; m=lb==l
    ar=m.sum()*H*H; s=2*ndimage.distance_transform_edt(np.pad(m,1)).max()*H
    edge=m[0].any()|m[-1].any()|m[:,0].any()|m[:,-1].any()
    print(tag,"area %.2f  thin %.2f  size %.1fx%.1f %s off %.2f"%(ar,s,np.ptp(np.where(m)[0])*H+H,np.ptp(np.where(m)[1])*H+H,"(joins body)" if edge else "",d[0][i0,j0]*H))
if __name__=="__main__":
    print("RIGHT ARM (dad side), planes y=const")
    for y in np.arange(-14,-2.9,.7):
        zc=128.6+(y+12)*.1; comp((-13.6,y,zc),(1,0,0),(0,0,1),2.6,2.6,"y %.1f"%y)
    print("LEFT ARM")
    for y in np.arange(-17,-4,1.): 
        comp((-38.3+(y+17)*-.12,y,132.6+(y+17)*.03),(1,0,0),(0,0,1),3,3,"y %.1f"%y)

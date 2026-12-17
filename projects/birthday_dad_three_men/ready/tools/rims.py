import sys,numpy as np; sys.argv=[sys.argv[0]]+sys.argv[1:]
from scipy import ndimage
import importlib.util
sp=importlib.util.spec_from_file_location("sec",__file__.replace("rims.py","sec.py")); S=importlib.util.module_from_spec(sp); sp.loader.exec_module(S)
L=np.load(sys.argv[1])["l"]; H=S.H
def ring(name,c,yc,r0,r1,step=10):
    print(name)
    for th in range(0,360,step):
        t=np.radians(th); u=np.array([np.cos(t),0,np.sin(t)]); 
        # sweep across depth: plane axes u (radial) and y
        P=np.array([c[0],yc,c[1]])+u*(r0+r1)/2
        a,b,o=S.solid(P,np.array(u),np.array([0,1.,0]),None,(r1-r0)/2,5.); lb,k=ndimage.label(o)
        # rim = component holding the frontmost black hit
        best=None
        for q in a:
            O=P+u*q; O[1]=-40; r=S.sc.run(np.float32([O]),np.float32([[0,1,0]]),output=1)
            if r["geomID"][0]>=0 and L[r["primID"][0]]==1:
                y=-40+r["tfar"][0]
                if best is None or y<best[0]: best=(y,q)
        if best is None: print("  %3d no rim"%th); continue
        i=int(round((best[1]-a[0])/H)); j=int(round((best[0]+.15-yc-b[0])/H)); 
        if not(0<=j<len(b)): print("  %3d out"%th,best); continue
        l=lb[i,j]
        if l==0: print("  %3d miss"%th,best); continue
        m=lb==l; ar=m.sum()*H*H; sz=2*ndimage.distance_transform_edt(np.pad(m,1)).max()*H; body=m[:,-1].any()
        # narrowest neck along depth if it joins the body
        w=m.sum(0)*H; w=w[w>0]
        print("  %3d x%.1f z%.1f y%.1f area %.2f thin %.2f depth %.1f width med %.2f min %.2f %s"%(th,P[0]+u[0]*best[1],P[2]+u[2]*best[1],best[0],ar,sz,len(w)*H,np.median(w),w[3:-3].min() if len(w)>8 else 0,"JOINS FACE" if body else ""))
ring("RIGHT LENS",(-18.9,127.1),-14.,1.5,7.5); ring("LEFT LENS",(-31.5,129.0),-15.5,1.5,8.5)

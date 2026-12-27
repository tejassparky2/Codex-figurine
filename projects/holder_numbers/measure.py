"""How wide is the flat end of the spool holders?  Ruler = the 200 mm rim of the Numakers spool in the owner's two photos (2026-12-28).  Pose of the spool from its rim, then the holder's face as a parallel circle in front of it."""
import cv2,numpy as np; from scipy.optimize import least_squares; from scipy.spatial import cKDTree
def proj(f,W,H,rv,C,off,d,r,n=720):
    R=cv2.Rodrigues(np.array([rv[0],rv[1],0.]))[0]; a=np.linspace(0,2*np.pi,n,endpoint=False); P=np.asarray(C)+(R@np.stack([off[0]+r*np.cos(a),off[1]+r*np.sin(a),np.full_like(a,-d)])).T; return np.c_[f*P[:,0]/P[:,2]+W/2,f*P[:,1]/P[:,2]+H/2]
near=lambda P,Q:cKDTree(Q).query(P)[0]
def pose(rim,f,W,H,R0=100.):
    c=rim.mean(0); L=np.ptp(rim,0).max(); best=None
    for a in(-.6,-.2,.2,.6):
        for b in(-.6,-.2,.2,.6):
            Z=f*2*R0/L; s=least_squares(lambda p:near(rim,proj(f,W,H,p[:2],p[2:5],(0,0),0,R0)),[a,b,(c[0]-W/2)*Z/f,(c[1]-H/2)*Z/f,Z],x_scale=[.1,.1,10,10,20],max_nfev=40); best=s if best is None or s.cost<best.cost else best
    return best.x,np.sqrt(2*best.cost/len(rim))
def face(q,P,f,W,H,off,sig=2.):
    best=None
    for d0 in(10,25):
        s=least_squares(lambda p:np.r_[near(P,proj(f,W,H,q[:2],q[2:5],(p[2],p[3]),p[0],p[1])),(p[2]-off[0])/sig*3,(p[3]-off[1])/sig*3],[d0,17,off[0],off[1]],x_scale=[5,2,2,2]); best=s if best is None or s.cost<best.cost else best
    return best.x,np.sqrt((best.fun[:-2]**2).mean())
def joint(rim,hole,f,W,H,R0=100.):      # pose from rim AND hole together (same axis): takes away the mirror solution
    c=rim.mean(0); L=np.ptp(rim,0).max(); S=[]
    for a in(-.6,-.2,.2,.6):
        for b in(-.6,-.2,.2,.6):
            Z=f*2*R0/L; S.append(least_squares(lambda p:np.r_[near(rim,proj(f,W,H,p[:2],p[2:5],(0,0),0,R0)),near(hole,proj(f,W,H,p[:2],p[2:5],(0,0),p[6],p[5])),(p[6]+2)/4*2,(p[5]-27.5)/2],[a,b,(c[0]-W/2)*Z/f,(c[1]-H/2)*Z/f,Z,27.5,0],x_scale=[.1,.1,10,10,20,2,4],max_nfev=60))
    s=min(S,key=lambda s:s.cost); return s.x,np.sqrt(2*s.cost/(len(rim)+len(hole)))

"""Do the FINAL print files stand in the pockets?  READY mesh -> tilt and turn undone -> soles against the pocket of
the base, plus the balance (centre of mass over the contact area).  Run from the repo root."""
import sys, json, zipfile, re, numpy as np, cv2
sys.path.insert(0,"scripts"); sys.path.insert(0,".")
from pipeline.basekit import measure_fit
J="projects/couple_green_saree/"; R=J+"models/print_ready/"
def ready(f):
    z=zipfile.ZipFile(f); best=None
    for n in z.namelist():
        if n.endswith(".model"):
            b=z.read(n)
            v=np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',b),dtype=float)
            t=np.array(re.findall(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"',b),dtype=np.int64)
            if best is None or len(t)>len(best[1]): best=(v,t)
    return best
def rx(a): a=np.radians(a); c,s=np.cos(a),np.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def rz(a): a=np.radians(a); c,s=np.cos(a),np.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def com(V,F):
    a,b,c=V[F[:,0]],V[F[:,1]],V[F[:,2]]; w=np.einsum("ij,ij->i",a,np.cross(b,c))/6; return ((a+b+c)/4*w[:,None]).sum(0)/w.sum(), w.sum()
C=[]
for p,f,tilt,turn in (("groom","CoupleGreenSaree-Groom-200mm-U1-v8-tilt45-STRONG-D-READY.3mf",-45,-75),
                      ("bride","CoupleGreenSaree-Bride-200mm-U1-v8-tilt15-FACE3-STRONGEAR-READY.3mf",-15,15)):
    z=np.load(J+f"color_v8/parts/{p}.npz"); P,PF=z["v"].astype(float),z["f"].astype(np.int64)
    C.append(com(P,PF))
    V,F=ready(R+f); best=None
    for s1 in (1,-1,0):
        for s2 in (1,-1):
            Q=(V@rx(s1*tilt).T)@rz(s2*turn).T
            e=np.abs(np.ptp(Q,0)-np.ptp(P,0)).max()
            if best is None or e<best[0]: best=(e,s1,s2,Q)
    e,s1,s2,Q=best; print(p,'tilt sign',s1,'turn sign',s2); Q=Q-(Q.min(0)-P.min(0))
    # fine fit on the soles only
    def sole(V,F):
        m=V[F][:,:,2].max(1)<V[:,2].min()+.05; return V[F[m]],m
    a,_=sole(P,PF); b,_=sole(Q,F)
    lo=a.reshape(-1,3).min(0)[:2]-3; hw=((a.reshape(-1,3).max(0)[:2]+3-lo)*10).astype(int)
    def ras(t):
        im=np.zeros((hw[1],hw[0]),np.uint8)
        for q in ((t[:,:,:2]-lo)*10).round().astype(np.int32): cv2.fillConvexPoly(im,q,1)
        return im>0
    A,B=ras(a),ras(b)
    print(p,"size diff %.3f mm"%e,"| sole area part %.1f ready %.1f mm2"%(A.sum()/100,B.sum()/100),"| IoU %.3f"%((A&B).sum()/(A|B).sum()),
          "| ready outside part grown .8 mm: %.2f mm2"%((B&~(cv2.dilate(A.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(17,17)))>0)).sum()/100))
fit=json.load(open(J+"base_v8/fit.json")); info=json.load(open(J+"base_v8/Couple-base.base.json"))
m=sum(w for _,w in C); g=sum(c*w for c,w in C)/m
pts=np.array([q for c in fit["contact"] for q in c],np.float32); h=cv2.convexHull(pts)
off=np.array(info["figure_offset_mm"]); bw,bd,_=info["base_mm"]
print("centre of mass",g.round(1),"distance inside the soles' hull %.1f mm"%cv2.pointPolygonTest(h,(float(g[0]),float(g[1])),True))
x,y=g[:2]+off[:2]; H=g[2]+off[2]
z=np.load(J+"base_v8/assembled.npz"); print(z.files); v=z[z.files[0]]; print("assembled bounds",v.min(0),v.max(0))
print("on the base: x %.1f y %.1f height %.1f, base %s"%(x,y,H,(bw,bd)))

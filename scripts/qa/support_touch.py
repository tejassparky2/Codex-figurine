"""where the supports touch the figure, per colour and per box, read from the sliced G-code
support_touch.py MODEL.npz(v,f,l upright) plate_1.gcode TILT_X [--names a,b,..] [--box NAME=x0,x1,y0,y1,z0,z1 ...] [--png OUT]
touch = mesh area (mm2) whose outside (0.05-0.45 mm along the normal) holds a 'Support interface' line; boxes are in the model's own coordinates"""
import argparse,re,numpy as np
from scipy.spatial import cKDTree
p=argparse.ArgumentParser(description=__doc__); p.add_argument("model"); p.add_argument("gcode"); p.add_argument("tilt",type=float); p.add_argument("--names"); p.add_argument("--box",action="append",default=[]); p.add_argument("--png"); a=p.parse_args()
z=np.load(a.model); V=z["v"].astype(float); F=z["f"].astype(int); l=z["l" if "l" in z else "labels"].astype(int); t=np.radians(a.tilt); c,s=np.cos(t),np.sin(t); R=np.array([[1,0,0],[0,c,-s],[0,s,c]]); W=V@R.T; W[:,2]-=W[:,2].min()
num=re.compile(r"([XYZE])(-?[\d.]+)"); x=y=h=0.; kind=""; P=[]; O=[]; layer=0
for q in open(a.gcode,errors="ignore"):
    if q.startswith(";TYPE:"): kind=q[6:].strip().lower(); continue
    if q.startswith("; FEATURE:"): kind=q[10:].strip().lower(); continue
    if q.startswith(";Z:"): h=float(q[3:]); continue
    if q[:3] in("G1 ","G0 "):
        d=dict(num.findall(q)); X=float(d.get("X",x)); Y=float(d.get("Y",y))
        if float(d.get("E",0))>0 and (X!=x or Y!=y):
            if kind.startswith("support interface"): n=max(1,int(np.hypot(X-x,Y-y)/.2)); k=np.linspace(0,1,n+1)[:,None]; P.append(np.c_[np.array([x,y])+k*np.array([X-x,Y-y]),np.full(n+1,h)])
            elif "outer wall" in kind or kind=="external perimeter" or "overhang" in kind: O.append((X,Y,h))
        x,y=X,Y
P=np.vstack(P) if P else np.zeros((0,3)); O=np.array(O)
off=np.median([O[:,:2].min(0)-W[:,:2].min(0),O[:,:2].max(0)-W[:,:2].max(0)],axis=0); W[:,:2]+=off
A,B,C=W[F[:,0]],W[F[:,1]],W[F[:,2]]; N=np.cross(B-A,C-A); ar=np.linalg.norm(N,axis=1)/2; N/=np.maximum(2*ar,1e-12)[:,None]; M=(A+B+C)/3; cand=np.flatnonzero(N[:,2]<.35)
d,i=cKDTree(P).query(M[cand],distance_upper_bound=.75); ok=np.isfinite(d); cand=cand[ok]; v=P[i[ok]]-M[cand]; up=(v*N[cand]).sum(1); hit=cand[(up>-.05)&(np.linalg.norm(v[:,:2],axis=1)<.45)]
nm=a.names.split(",") if a.names else [str(k) for k in range(l.max()+1)]; U=V[F].mean(1)
print("interface points",len(P),"offset",off.round(2),"touched mm2 total",ar[hit].sum().round(1),{nm[k]:float(ar[hit][l[hit]==k].sum().round(1)) for k in np.unique(l[hit])})
for b in a.box:
    n,q=b.split("="); q=list(map(float,q.split(","))); m=np.all([(U[hit][:,k]>=q[2*k])&(U[hit][:,k]<=q[2*k+1]) for k in range(3)],axis=0); g=hit[m]; print(" ",n,"mm2",ar[g].sum().round(2),{nm[k]:float(ar[g][l[g]==k].sum().round(2)) for k in np.unique(l[g])},"z",U[g][:,2].min().round(1) if len(g) else "",U[g][:,2].max().round(1) if len(g) else "")
if a.png:
    import sys; sys.path[:0]=["projects/saint_serpent_throne/color_v3/work/tools","projects/saint_serpent_throne/color_v3/work"]; import rv,cv2
    L=l.copy(); L[:]=0; L[hit]=1; K=rv.Look(V,F,L,["#D8D4CE","#FF00FF"]); T=[np.asarray(K.shot(np.array([(V[:,0].min()+V[:,0].max())/2,(V[:,1].min()+V[:,1].max())/2,V[:,2].max()-.21*np.ptp(V[:,2])]),max(np.ptp(V[:,0])*.46,.24*np.ptp(V[:,2])),yw,el,800,mode="lit")[0])[...,:3] for yw,el in((0,0),(0,-40),(35,0),(-35,0))]; cv2.imwrite(a.png,np.vstack([np.hstack(T[:2]),np.hstack(T[2:])])[...,::-1])

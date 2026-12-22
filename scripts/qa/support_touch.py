"""where the supports touch the figure, per colour and per box, read from the sliced G-code
support_touch.py MODEL.npz(v,f,l upright) plate_1.gcode TILT_X [--names a,b,..] [--box NAME=x0,x1,y0,y1,z0,z1 ...] [--png OUT]
touch = mesh area (mm2) whose outside (0.05-0.45 mm along the normal) holds a 'Support interface' line; boxes are in the model's own coordinates"""
import argparse,re,numpy as np
from scipy.spatial import cKDTree
p=argparse.ArgumentParser(description=__doc__); p.add_argument("model"); p.add_argument("gcode"); p.add_argument("tilt",type=float); p.add_argument("--names"); p.add_argument("--box",action="append",default=[]); p.add_argument("--save"); p.add_argument("--png"); a=p.parse_args()
z=np.load(a.model); V=z["v"].astype(float); F=z["f"].astype(int); l=z["l" if "l" in z else "labels"].astype(int); t=np.radians(a.tilt); c,s=np.cos(t),np.sin(t); R=np.array([[1,0,0],[0,c,-s],[0,s,c]]); W=V@R.T; W[:,2]-=W[:,2].min()
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).resolve().parents[1])); import fast3mf
g=fast3mf.gcode(a.gcode); A0,A1,h=fast3mf.segments(g,lambda k:k.lower().startswith("support interface")); n=np.maximum(1,(np.hypot(*(A1-A0).T)/.2).astype(int)); i=np.repeat(np.arange(len(n)),n+1); k=(np.arange(len(i))-np.repeat(np.cumsum(n+1)-n-1,n+1))/n[i]
P=np.c_[A0[i]+k[:,None]*(A1-A0)[i],h[i]]; O=fast3mf.segments(g,lambda k:"outer wall" in k.lower() or k.lower()=="external perimeter" or "overhang" in k.lower())[1]
off=np.median([O[:,:2].min(0)-W[:,:2].min(0),O[:,:2].max(0)-W[:,:2].max(0)],axis=0); W[:,:2]+=off
A,B,C=W[F[:,0]],W[F[:,1]],W[F[:,2]]; N=np.cross(B-A,C-A); ar=np.linalg.norm(N,axis=1)/2; N/=np.maximum(2*ar,1e-12)[:,None]; M=(A+B+C)/3; cand=np.flatnonzero(N[:,2]<.35)
d,i=cKDTree(P).query(M[cand],distance_upper_bound=.75); ok=np.isfinite(d); cand=cand[ok]; v=P[i[ok]]-M[cand]; up=(v*N[cand]).sum(1); hit=cand[(up>-.05)&(np.linalg.norm(v[:,:2],axis=1)<.45)]
np.save(a.save,hit) if a.save else None
nm=a.names.split(",") if a.names else [str(k) for k in range(l.max()+1)]; U=V[F].mean(1)
print("interface points",len(P),"offset",off.round(2),"touched mm2 total",ar[hit].sum().round(1),{nm[k]:float(ar[hit][l[hit]==k].sum().round(1)) for k in np.unique(l[hit])})
for b in a.box:
    n,q=b.split("="); q=list(map(float,q.split(","))); m=np.all([(U[hit][:,k]>=q[2*k])&(U[hit][:,k]<=q[2*k+1]) for k in range(3)],axis=0); g=hit[m]; print(" ",n,"mm2",ar[g].sum().round(2),{nm[k]:float(ar[g][l[g]==k].sum().round(2)) for k in np.unique(l[g])},"z",U[g][:,2].min().round(1) if len(g) else "",U[g][:,2].max().round(1) if len(g) else "")
if a.png:
    import sys; sys.path[:0]=["projects/saint_serpent_throne/color_v3/work/tools","projects/saint_serpent_throne/color_v3/work"]; import rv,cv2
    L=l.copy(); L[:]=0; L[hit]=1; K=rv.Look(V,F,L,["#D8D4CE","#FF00FF"]); T=[np.asarray(K.shot(np.array([(V[:,0].min()+V[:,0].max())/2,(V[:,1].min()+V[:,1].max())/2,V[:,2].max()-.21*np.ptp(V[:,2])]),max(np.ptp(V[:,0])*.46,.24*np.ptp(V[:,2])),yw,el,800,mode="lit")[0])[...,:3] for yw,el in((0,0),(0,-40),(35,0),(-35,0))]; cv2.imwrite(a.png,np.vstack([np.hstack(T[:2]),np.hstack(T[2:])])[...,::-1])

"""her hanging jhumka joined to the neck by a skin-coloured web behind the disc (gap 3.4 mm), hidden from the front."""
import sys, numpy as np, manifold3d as m3; sys.path.insert(0,"scripts/qa")
from joint_relief import mk, back
W="projects/couple_bust_glasses_saree/ready/work/"; Z={k:np.load(W+"b4.npz")[k] for k in ("v","f","l","cap","brush_gold")}; i=m3.Manifold.reserve_ids(2); B=mk(Z["v"],Z["f"],i)
c=Z["v"][Z["f"]].mean(1); g=Z["brush_gold"].astype(bool)&(c[:,2]>70.5)&(c[:,2]<79)&(c[:,0]>27)&(c[:,0]<35.6)&(c[:,1]<-22)&(c[:,1]>-29); cen=c[g].mean(0); n=np.array([.09,.99,.0]); n/=np.linalg.norm(n); u=np.array([n[1],-n[0],0]); print("centre",cen)
def ring(t,w,z0,z1,k=48): a=np.linspace(0,2*np.pi,k,endpoint=False); return cen*[1,1,0]+n*t+np.outer(np.cos(a)*w/2,u)+np.outer((z0+z1)/2+np.sin(a)*(z1-z0)/2,[0,0,1])
web=m3.Manifold.hull_points(np.r_[ring(.5,2.2,72.6,79.2),ring(3.2,2.4,72.4,80),ring(6.4,3.4,72,81)].astype("f4")); ribs=m3.Manifold()
# one SOLID skin-coloured backing behind all five drops (owner 2026-12-18: strong for support removal + shipping); lower edge follows the drops, 45 deg down to the neck
D=[(-3.5,71.2),(-1.7,69.6),(0,68.5),(1.7,69.5),(3.5,71.3)]
def sec(x,tip): return [cen*[1,1,0]+n*t+u*x*k+[0,0,q] for t,k,a,b in ((.9,1,.1,5),(3.6,.97,-2.6,5.5),(6.6,.95,-5.6,5)) for q in (tip+a,tip+b)]
for (x0,t0),(x1,t1) in zip(D[:-1],D[1:]): ribs=ribs+m3.Manifold.hull_points(np.array(sec(x0-(.35 if x0==-3.5 else .05),t0)+sec(x1+(.35 if x1==3.5 else .05),t1),"f4"))
C=B+web+ribs; p=sorted(C.decompose(),key=lambda m:-m.volume()); z,src=back(p[0],i,Z,len(Z["f"])); w=src<0; z["l"][w]=0; z["cap"][w]=False; z["brush_gold"][w]=False; np.savez(W+"b5.npz",**z); print("added mm3",round(p[0].volume()-B.volume(),1),"new faces",w.sum(),len(p))

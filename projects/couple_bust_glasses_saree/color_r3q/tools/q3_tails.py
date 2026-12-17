"""q3_tails.py IN OUT : owner circle 2026-12-18 (past her left brow tail): the old sculpted brow ran on ~3 mm past the painted tail on both sides -> smoothed with scripts/auto/clay_smooth.py."""
import sys; sys.path[:0]=["scripts","scripts/auto","."]; import numpy as np; from clay_smooth import smooth_along
z=np.load(sys.argv[1]); o={k:z[k] for k in z.files}; V=z["v"].astype(float); F=z["f"].astype(np.int64); B=V[np.unique(F[z["l"]==1])]
bx=lambda a:np.all((B>np.array(a[0]))&(B<np.array(a[1])),1); l=B[bx(((12,-26.3,91.9),(16.3,-19.2,95)))]; l=l[l[:,0].argmax()]; r=B[bx(((5.8,-12,94.5),(8.4,-5.2,96.7)))]; r=r[r[:,1].argmax()]
def pick(i,j,a,b,k,s): m=np.flatnonzero((np.abs(V[:,i]-a)<.12)&(np.abs(V[:,j]-b)<.12)); return V[m[(s*V[m,k]).argmin()]]
L1,L2=pick(0,2,17.3,91.5,1,1),pick(0,2,18.6,90.5,1,1); R1=pick(1,2,-4.6,95.3,0,1); print("left",l.round(2),L1.round(2),L2.round(2)," right",r.round(2),R1.round(2))
V=smooth_along(V,F,[l,L1,L2],1.2,1.0,4.5); V=smooth_along(V,F,[r,R1],.8,.8,3.6); o["v"]=V.astype(z["v"].dtype); np.savez(sys.argv[2],**o)

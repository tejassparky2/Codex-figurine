"""r5b_biscuit.py IN OUT [--dry] : the biscuit is one sculpted box (frame = r5_biscuit.py: axes from the yellow face normals). Skin faces INSIDE the box section
(both short axes within the yellow extent + TOL) that look away from the box axis and touch the yellow become yellow, all the way to the finger end.
Why not retouch.py: the outline would have to follow her finger contact line from one view; the box planes give it exactly. Fingers stay skin (outside the section)."""
import sys, numpy as np; sys.path.insert(0,"C:/Users/tejas/Documents/figurines/projects/scarf_lady_labrador/color_r5/tools")
from c5 import *
import scipy.sparse as sp, scipy.sparse.csgraph as cg
TOL=.12
D=load(sys.argv[1]); V,F,L=D["v"],D["f"],D["l"].copy(); n=len(F); cen=V[F].mean(1); A=area(V,F)
N=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); N/=np.linalg.norm(N,axis=1)[:,None]+1e-12
zone=(cen[:,0]>10)&(cen[:,0]<45)&(cen[:,2]>74)&(cen[:,2]<96)&(cen[:,1]<-25)
y=zone&(L==YELLOW); a,b=adj(F); k=y[a]&y[b]; nc,cp=cg.connected_components(sp.coo_matrix((np.ones(k.sum()),(a[k],b[k])),shape=(n,n)),directed=False)
big=np.argmax(np.bincount(cp[y],A[y],nc)); y&=cp==big
w=A[y]; C=(N[y]*w[:,None]).T@N[y]; ev,E=np.linalg.eigh(C); E=E.T; o=(cen[y]*w[:,None]).sum(0)/w.sum(); q=(cen-o)@E.T; nq=N@E.T
ext=[]
for i in range(3):
    lo=[np.average(q[y&(s*nq[:,i]>.85),i],weights=A[y&(s*nq[:,i]>.85)]) if A[y&(s*nq[:,i]>.85)].sum()>3 else None for s in (-1,1)]; ext.append(lo); print("axis",i,"planes",lo,"yellow q range %.2f..%.2f"%(q[y,i].min(),q[y,i].max()))
full=[i for i in range(3) if None not in ext[i]]; lax=[i for i in range(3) if None in ext[i]]
print("section axes",full,"open axes",lax)
sec=zone.copy()
for j in full: sec&=(q[:,j]>ext[j][0]-TOL)&(q[:,j]<ext[j][1]+TOL)
outw=sum(((q[:,j]-(ext[j][0]+ext[j][1])/2)/((ext[j][1]-ext[j][0])/2))*nq[:,j] for j in full)
for j in lax: outw=outw+np.abs(nq[:,j])                                   # end faces look along the open axis
cand=sec&(L==SKIN)&~D["protect"]&(outw>.25)
k=(cand|y)[a]&(cand|y)[b]; nc,cp=cg.connected_components(sp.coo_matrix((np.ones(k.sum()),(a[k],b[k])),shape=(n,n)),directed=False); to=cand&(cp==cp[np.flatnonzero(y)[0]])
print("skin on the biscuit -> yellow: %.2f mm2 (%d faces; candidates %.2f mm2), q along open axis %s"%(A[to].sum(),to.sum(),A[cand].sum(),[(q[to,j].min().round(2),q[to,j].max().round(2)) for j in lax] if to.any() else "-"))
if A[to].sum()>60: print("STOP: too much"); sys.exit(1)
if "--dry" in sys.argv: sys.exit(0)
L[to]=YELLOW; D["l"]=L; save(sys.argv[2],D)

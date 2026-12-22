"""r5_biscuit.py IN OUT : the biscuit is one sculpted box: pink that sits ON the box faces (the end inside the dog's mouth, a jagged yellow|pink line across a flat face)
becomes yellow.  Box = PCA frame of the yellow biscuit faces; a pink face joins when it lies on one of the box planes (0.3 mm, normal within 32 deg) and is connected to the yellow.
GAP: clay_snap skips yellow|pink (no clear fold: the line runs across a flat face); a flood by fold angle leaked into the mouth (346 mm2)."""
from c5 import *
import scipy.sparse as sp, scipy.sparse.csgraph as cg
D=load(sys.argv[1]); V,F,L=D["v"].astype(float),D["f"],D["l"]; n=len(F); cen=V[F].mean(1); A=area(V,F)
N=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); N/=np.linalg.norm(N,axis=1)[:,None]+1e-12
zone=(cen[:,0]>10)&(cen[:,0]<45)&(cen[:,2]>74)&(cen[:,2]<96)&(cen[:,1]<-25)
y=zone&(L==YELLOW); a,b=adj(F); k=y[a]&y[b]; nc,cp=cg.connected_components(sp.coo_matrix((np.ones(k.sum()),(a[k],b[k])),shape=(n,n)),directed=False)
big=np.argmax(np.bincount(cp[y],A[y],nc)); y&=cp==big; print("biscuit yellow %.1f mm2"%A[y].sum())
# box axes from the face normals (three orthogonal clusters), not from the visible part's shape
w=A[y]; C=(N[y]*w[:,None]).T@N[y]; ev,E=np.linalg.eigh(C); E=E.T; o=(cen[y]*w[:,None]).sum(0)/w.sum(); q=(cen-o)@E.T; nq=N@E.T
planes=[]
for i in range(3):
    for s in (1,-1):
        m=y&(s*nq[:,i]>.85)
        if A[m].sum()>3: d=np.average(q[m,i],weights=A[m]); planes.append((i,s,d,A[m].sum())); print("plane axis %d side %+d at %.2f mm, %.1f mm2"%(i,s,d,A[m].sum()))
ext=[(min(p[2] for p in planes if p[0]==i),max(p[2] for p in planes if p[0]==i)) if sum(p[0]==i for p in planes)==2 else None for i in range(3)]; print("extent",ext)
cand=np.zeros(n,bool)
for i,s,d,_ in planes:
    m=zone&(L==PINK)&~D["protect"]&(s*nq[:,i]>.85)&(np.abs(q[:,i]-d)<.3)
    for j in range(3):
        if j!=i and ext[j] is not None: m&=(q[:,j]>ext[j][0]-.3)&(q[:,j]<ext[j][1]+.3)
    cand|=m
    ms=zone&(L==0)&~D["protect"]&(s*nq[:,i]>.9)&(np.abs(q[:,i]-d)<.25)          # skin painted on a flat box face beside her fingers (underside): same rule, tighter
    for j in range(3):
        if j!=i and ext[j] is not None: ms&=(q[:,j]>ext[j][0]-.1)&(q[:,j]<ext[j][1]+.1)
    skin_c=ms if i==planes[0][0] and s==planes[0][1] else (skin_c|ms)
# end face inside the mouth: pink faces that face along the long axis (away from the outer end) inside the box section
lax=[i for i in range(3) if ext[i] is None][0]; sgn=-[p[1] for p in planes if p[0]==lax][0]; sec=np.ones(n,bool)
for j in range(3):
    if j!=lax: sec&=(q[:,j]>ext[j][0]-.05)&(q[:,j]<ext[j][1]+.05)
endf=zone&(L==PINK)&~D["protect"]&(sgn*nq[:,lax]>.85)&sec
kk=(endf|cand|y)[a]&(endf|cand|y)[b]; nc,cp=cg.connected_components(sp.coo_matrix((np.ones(kk.sum()),(a[kk],b[kk])),shape=(n,n)),directed=False); endf&=cp==cp[np.flatnonzero(y)[0]]
allq=sgn*q[(cand|y)&sec,lax]; dend=np.average(sgn*q[endf,lax],weights=A[endf]) if endf.any() else np.percentile(allq,99.5); print("inner end at %.2f mm (end face %.2f mm2)"%(dend,A[endf].sum()))
# bevels: what is left pink inside the box (rounded edges between the faces)
from scipy.spatial import cKDTree                                   # (the whole box volume was tried: 95.6 mm2, it ran over the tongue that lies inside the section)
bev=np.zeros(n,bool); base=zone&(L==PINK)&~D["protect"]&sec&(sgn*q[:,lax]<dend+.05)
tr=[j for j in range(3) if j!=lax]; outw=sum(((q[:,j]-(ext[j][0]+ext[j][1])/2)/((ext[j][1]-ext[j][0])/2))*nq[:,j] for j in tr)>.25   # faces of the box look away from its axis; the tongue pressed into the section looks AT it
base&=outw
for it in range(3):
    src=cand|endf|bev|y; i=np.flatnonzero(base&~bev); dd,_=cKDTree(cen[src]).query(cen[i]); bev[i[dd<.3]]=True
print("bevel strips %.2f mm2"%A[bev].sum())
cand|=endf|bev
k=(cand|y)[a]&(cand|y)[b]; nc,cp=cg.connected_components(sp.coo_matrix((np.ones(k.sum()),(a[k],b[k])),shape=(n,n)),directed=False); to=cand&(cp==cp[np.flatnonzero(y)[0]])
print("skin on the box faces -> yellow: %.2f mm2"%A[skin_c].sum())
if A[skin_c].sum()>70: print("STOP skin"); sys.exit(1)
to|=skin_c
if A[to].sum()>160: print("STOP: too much (%.1f mm2)"%A[to].sum()); sys.exit(1)
L=L.copy(); L[to]=YELLOW; D["l"]=L; print("pink -> yellow on the biscuit: %.2f mm2, %d faces (candidates %.2f mm2)"%(A[to].sum(),to.sum(),A[cand].sum())); save(sys.argv[2],D)

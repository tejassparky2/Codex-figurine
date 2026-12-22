"""probe.py MESH : centres of the black pieces on the dog's head (nose, eyes) + normals, to place retouch views."""
import sys, numpy as np; sys.path.insert(0,"C:/Users/tejas/Documents/figurines/projects/scarf_lady_labrador/color_r5/tools")
from c5 import *
import scipy.sparse as sp, scipy.sparse.csgraph as cg
D=load(sys.argv[1]); V,F,L=D["v"],D["f"],D["l"]; cen=V[F].mean(1); A=area(V,F)
N=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12
dog=(cen[:,0]>18)&(cen[:,0]<68)&(cen[:,1]>-72)&(cen[:,1]<-12)&(cen[:,2]>90)&(cen[:,2]<128)
a,b=adj(F); k=(L[a]==1)&(L[b]==1)&dog[a]; n=len(F)
nc,cp=cg.connected_components(sp.coo_matrix((np.ones(k.sum()),(a[k],b[k])),shape=(n,n)),directed=False)
s=dog&(L==1); ar=np.bincount(cp[s],A[s],nc)
for c in np.argsort(-ar)[:6]:
    m=s&(cp==c); w=A[m]; c0=(cen[m]*w[:,None]).sum(0)/w.sum(); nn=(N[m]*w[:,None]).sum(0); nn/=np.linalg.norm(nn)
    print("piece %.1f mm2 centre %s normal %s bbox %s %s"%(ar[c],np.round(c0,2),np.round(nn,2),np.round(cen[m].min(0),1),np.round(cen[m].max(0),1)))

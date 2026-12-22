import numpy as np
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
z=np.load('projects/scarf_lady_labrador/split8/parts/lady_t.npz'); v=z['v'].astype(float); f=z['f'].astype(np.int64); l=z['l'].astype(int); T=v[f]; n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); a=np.linalg.norm(n,axis=1)/2; n/=2*a[:,None]+1e-15; c=T.mean(1)
e=np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],1); i=np.tile(np.arange(len(f)),3); q=np.lexsort(e.T[::-1]); e=e[q]; i=i[q]; s=(e[1:]==e[:-1]).all(1); A,B,E=i[:-1][s],i[1:][s],e[:-1][s]
cs=(n[A]*n[B]).sum(1); conc=((c[B]-c[A])*n[A]).sum(1)>1e-5
for deg in (180,60,45,35,25,20):
    ok=(l[A]==l[B])&np.isin(l[A],(4,5))&~(conc&(cs<np.cos(np.radians(deg)))); m,k=connected_components(coo_matrix((np.ones(ok.sum()),(A[ok],B[ok])),shape=(len(f),)*2),directed=False); w=np.bincount(k,a); u=[t for t in np.unique(k[np.isin(l,(4,5))]) if w[t]>3]; print('crease cut',deg); [print('   ','yg'[l[k==t][0]-4],round(w[t],1),c[k==t].min(0).round(1),c[k==t].max(0).round(1)) for t in u]
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
m=(l==4)&(c[:,2]>85.3)&(c[:,0]<0)&(c[:,2]<99); fr=m&(c[:,1]<-26); w=np.linalg.svd(n[fr]*a[fr,None]**.5,full_matrices=False)[2]; d=w[2]*np.sign(w[2][2]); print('axis',d.round(3)); o=c[fr].mean(0); s1=np.cross(d,[0,0,1.]); s1/=np.linalg.norm(s1); s2=np.cross(d,s1); near=(np.abs(c-o)<14).all(1)&(l!=5)
p=c-o; h=p@d; fig,ax=plt.subplots(1,3,figsize=(21,7))
for i,(h0,h1) in enumerate(((-4,-2),(0,2),(3,5))):
    k=near&(h>h0)&(h<h1); ax[i].scatter(p[k]@s1,p[k]@s2,s=2,c=np.array(['tan','black','white','blue','gold','grey','tan','pink'])[l[k]]); ax[i].set_aspect('equal'); ax[i].grid(); ax[i].set_title(f'h {h0}..{h1}')
plt.tight_layout(); plt.savefig('projects/scarf_lady_labrador/split8/probe.png',dpi=60); print('o',o.round(2),'s1',s1.round(3),'s2',s2.round(3))

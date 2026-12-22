"""list every scarf stripe edge (blue 3 / yellow 4 / grey 5), its best plane and how wavy it is"""
import numpy as np,sys
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
z=np.load(sys.argv[1]); v=z['v'].astype(float); f=z['f'].astype(np.int64); l=z['l'].astype(int)
e=np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],1); i=np.tile(np.arange(len(f)),3); q=np.lexsort(e.T[::-1]); e=e[q]; i=i[q]; s=(e[1:]==e[:-1]).all(1); A,B,E=i[:-1][s],i[1:][s],e[:-1][s]
for a,b in ((3,4),(4,5),(3,5)):
    m=((l[A]==a)&(l[B]==b))|((l[A]==b)&(l[B]==a)); x=E[m]; n,c=connected_components(coo_matrix((np.ones(len(x)),(x[:,0],x[:,1])),shape=(len(v),)*2),directed=False); k=c[x[:,0]]
    for t in np.unique(k):
        y=x[k==t]; L=np.linalg.norm(v[y[:,0]]-v[y[:,1]],axis=1).sum()
        if L<1: print((a,b),'tiny',round(L,2),v[y[0,0]].round(1)); continue
        p=v[np.unique(y)]; print((a,b),'len %.1f'%L,'lo',p.min(0).round(1),'hi',p.max(0).round(1))

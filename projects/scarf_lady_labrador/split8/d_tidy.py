"""d_tidy.py : colours that only came along with the split membrane or as specks (< .3 mm2, one piece) go to their neighbour, so no spool is loaded for nothing"""
import numpy as np
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
O='projects/scarf_lady_labrador/split8/parts/'; N=['skin','black','white','blue','yellow','grey','cream','pink']
for n,sw in (('lady',{7:4}),('dog',{4:7})):
    z=dict(np.load(O+n+'.npz',allow_pickle=True)); v=z['v'].astype(float); f=z['f'].astype(np.int64); l=z['l'].astype(int); T=v[f]; a=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)/2
    for k,t in sw.items(): print(n,N[k],'->',N[t],round(a[l==k].sum(),3)); l[l==k]=t
    e=np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],1); i=np.tile(np.arange(len(f)),3); q=np.lexsort(e.T[::-1]); e=e[q]; i=i[q]; s=(e[1:]==e[:-1]).all(1); A,B=i[:-1][s],i[1:][s]
    for r in range(3):
        same=l[A]==l[B]; m,c=connected_components(coo_matrix((np.ones(same.sum()),(A[same],B[same])),shape=(len(f),)*2),directed=False); ca=np.bincount(c,a); small=ca[c]<.3; x=~same&small[A]&~small[B]; y=~same&small[B]&~small[A]; nb=np.r_[c[A[x]],c[B[y]]]; to=np.r_[l[B[x]],l[A[y]]]
        if not len(nb): break
        h=np.zeros((m,8)); np.add.at(h,(nb,to),1); k=h.sum(1)>0; new=l.copy(); w=k[c]&small; new[w]=h.argmax(1)[c[w]]; ch=np.unique(c[w]); print(n,'round',r,'specks recoloured',len(ch),'area %.2f'%ca[ch].sum()); l=new
    z['l']=l.astype('i4'); np.savez(O+n+'_t.npz',**z); print(n,{N[k]:round(float(a[l==k].sum()),1) for k in np.unique(l)})

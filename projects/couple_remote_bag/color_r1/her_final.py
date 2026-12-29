"""her_final.py : lips get the red of the dress (customer's choice 29 Dec), the skin island in the corner of her mouth becomes lip, crumbs on her face go to their neighbours (h2 -> h3)"""
import sys; sys.path[:0]=['scripts']
import numpy as np, npz_store, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
S='projects/couple_remote_bag/color_r1/work/'; z=dict(np.load(S+'h2.npz')); v,f,l=z['v'].astype(float),z['f'].astype(np.int64),z['l'].astype(int).copy(); l[l==5]=4
A=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)/2; c=v[f].mean(1); e=np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],1); w=np.tile(np.arange(len(f)),3); o=np.lexsort((e[:,1],e[:,0])); e,w=e[o],w[o]; s=(e[1:]==e[:-1]).all(1); a,b=w[:-1][s],w[1:][s]
face=(c[:,0]<-8)&(c[:,1]<-2)&(c[:,2]>78)
for rnd in range(4):
    k=l[a]==l[b]; n,q=connected_components(sp.coo_matrix((np.ones(k.sum()),(a[k],b[k])),(len(f),)*2),False); S1=np.bincount(q,A); lab=np.zeros(n,int); lab[q]=l; lim=np.where(lab==0,3.,.25); nf=np.bincount(q,face)>0; bad=(S1<lim)&nf; x=~k; T=np.zeros((n,6)); np.add.at(T,(q[a[x]],l[b[x]]),1); np.add.at(T,(q[b[x]],l[a[x]]),1); m=bad&(T.sum(1)>0); to=T.argmax(1)
    if not m.any(): break
    print('round',rnd,'patches',int(m.sum()),[(int(lab[i]),int(to[i]),round(S1[i],3),c[q==i].mean(0).round(0).tolist()) for i in np.flatnonzero(m)[:8]]); g=m[q]; to[lab==0]=4; l[g]=to[q[g]]          # a skin island at the mouth becomes lip, as in the picture he chose
z['l']=l.astype(z['l'].dtype); np.savez(S+'h3.npz',**z); print('labels',np.unique(l),'faces',len(f))

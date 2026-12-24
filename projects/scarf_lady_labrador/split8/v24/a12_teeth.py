import numpy as np
from scipy.spatial import cKDTree
O='C:/Users/tejas/AppData/Local/Temp/claude/s/807956082965/scratchpad/mouth/'
a=np.load('projects/scarf_lady_labrador/split8/v24/w/v7/lady.npz'); d=np.load(O+'w3.npz'); v,f,l=d['v'],d['f'],d['l'].copy(); C=v[f].mean(1)
N=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); A=np.linalg.norm(N,axis=1)/2; n=N/(2*A[:,None]+1e-12)
box=(C[:,2]>107)&(C[:,2]<117.5)&(C[:,1]<-28)&(C[:,0]>-42)&(C[:,0]<-20)
ca=a['v'][a['f']].mean(1); q=(ca[:,2]>105)&(ca[:,2]<119)&(ca[:,1]<-26)&(ca[:,0]>-44)&(ca[:,0]<-18); K=cKDTree(ca[q]); was=a['l'][q][K.query(C[box])[1]]
B=np.where(box)[0]; new=B[(l[B]==2)&(was==0)]                       # white now, skin in v7
e=np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],1); fi=np.tile(np.arange(len(f)),3); o=np.lexsort(e.T); e,fi=e[o],fi[o]; s=(e[1:]==e[:-1]).all(1); x,y=fi[:-1][s],fi[1:][s]
m=n*A[:,None]; 
for _ in range(3): k=m.copy(); np.add.at(k,x,m[y]*.5); np.add.at(k,y,m[x]*.5); m=k                 # smooth normals a little: one flipped sliver does not decide
nn=m/(np.linalg.norm(m,axis=1)[:,None]+1e-12); lip=new[(nn[new,2]>.30)|(nn[new,2]<-.80)]; l[lip]=0; print('white again skin (lip, faces up): %.2f mm2, stays white (tooth wall): %.2f mm2'%(A[lip].sum(),A[new].sum()-A[lip].sum()))
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components as cc
for r in range(3):                                                   # specks and thin tips take the colour round them
    w=l[x]==l[y]; _,lab=cc(coo_matrix((np.ones(w.sum()),(x[w],y[w])),(len(f),)*2),directed=False); ar=np.bincount(lab,A); sm=B[(ar[lab[B]]<.12)&np.isin(l[B],(0,2))]; l[sm]=2-l[sm]; print('specks',len(np.unique(lab[sm])),'%.3f mm2'%A[sm].sum())
np.savez(O+'w4.npz',v=v,f=f,l=l)

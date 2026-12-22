import sys, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0,'color_r1e'); import r1e, rv, ffcam
z=r1e.load(sys.argv[1],'groom'); V=z['V'];F=z['f'].astype(np.int64);L=z['l'].astype(np.int64)
fr=np.load(sys.argv[2]).astype(bool); pr=np.load(sys.argv[3]).astype(bool)
o,eu,ev,en,_=r1e.frame('groom'); C=V[F].mean(1); q=C-o; A=r1e.areas(V,F)
win=(np.abs(q@eu)<16)&(np.abs(q@ev)<9)&(q@en>-22)
out=np.zeros(len(F),bool)
for lab,other in ((1,0),(0,1)):
    cand=win&(L==lab)&~pr&~z['cap'].astype(bool)
    if lab==1: cand&=~fr
    idx=np.flatnonzero(cand); sub=F[idx]
    # edge adjacency (not vertex) for components
    import itertools
    M=coo_matrix((np.ones(3*len(idx)),(np.tile(np.arange(len(idx)),3),np.r_[sub[:,0],sub[:,1],sub[:,2]])),shape=(len(idx),len(V))).tocsr()
    n,comp=connected_components(M@M.T,directed=False); ca=np.bincount(comp,A[idx],n)
    sm=ca<float(sys.argv[5]) if lab==1 else ca<0.05
    print('label',lab,'comps',n,'small',sm.sum(),'mm2',round(ca[sm].sum(),3), 'sizes', np.round(np.sort(ca[sm])[::-1][:10],3))
    if lab==1: out[idx[sm[comp]]]=True
np.save(sys.argv[4],out)

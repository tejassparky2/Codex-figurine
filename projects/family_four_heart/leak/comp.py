import sys,numpy as np
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
R="C:/Users/tejas/Documents/figurines"
def load(p):
    z=np.load(p); return z["v"].astype(float),z["f"].astype(np.int64),z["l"].astype(int)
def adj(V,F):
    fa=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); ix=np.tile(np.arange(len(F)),3); k=fa[:,0]*len(V)+fa[:,1]; o=np.argsort(k,kind="stable"); s=k[o]; e=np.where(s[1:]==s[:-1])[0]; return ix[o][e],ix[o][e+1]
def comps(n,a,b,m):
    k=m[a]&m[b]; return connected_components(coo_matrix((np.ones(k.sum()),(a[k],b[k])),shape=(n,n)),directed=False)[1]
def area(V,F): return np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2

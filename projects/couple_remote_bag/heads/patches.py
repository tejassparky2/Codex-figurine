"""patches.py : every colour patch on the cut pieces, small ones are leaks"""
import sys, numpy as np, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
for n in ('w_body','w_head','m_body','m_head'):
    z=np.load(f'projects/couple_remote_bag/heads/w/{n}.npz'); v,f,l=z['v'],z['f'].astype(np.int64),z['l'].astype(int); N=len(f); e=np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],1); k=e[:,0]*len(v)+e[:,1]; fi=np.tile(np.arange(N),3); o=np.argsort(k,kind='stable'); a,b=fi[o[0::2]],fi[o[1::2]]; bad=(k[o[0::2]]!=k[o[1::2]]).sum(); s=l[a]==l[b]; m,c=connected_components(sp.coo_matrix((np.ones(s.sum()),(a[s],b[s])),(N,N)),False); A=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)/2; S=np.bincount(c,A); C=v[f].mean(1); P=np.stack([np.bincount(c,A*C[:,i])/np.maximum(S,1e-12) for i in range(3)],1); L=np.zeros(m,int); L[c]=l
    print(n,'open edges',bad,'|',m,'patches, over 0.05 mm2:',' '.join(f"{'skin black white blue red x'.split()[L[i]]}:{S[i]:.2f}@{np.round(P[i],0).astype(int).tolist()}" for i in np.argsort(-S) if .05<S[i]<40),'| crumbs under 0.05:',(S<=.05).sum())

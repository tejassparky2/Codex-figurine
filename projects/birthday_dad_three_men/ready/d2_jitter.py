"""corners closer than 0.02 mm to their neighbour (left by boolean unions) pushed a few um apart, so the 3MF's rounded coordinates never coincide. d2_jitter.py IN OUT"""
import sys,numpy as np
z=np.load(sys.argv[1]); V=z["v"].astype(float).copy(); F=z["f"].astype(np.int64); rg=np.random.default_rng(1)
e=np.unique(np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1),axis=0)
for k in range(30):
    d=np.linalg.norm(V[e[:,0]]-V[e[:,1]],axis=1); b=e[d<.003]
    if not len(b): break
    i=np.unique(b[:,0]); s=rg.normal(size=(len(i),3)); s*=.006/np.linalg.norm(s,axis=1)[:,None]; s[V[i,2]<.05,2]=0; V[i]+=s; print("pass",k,"short edges",len(b))
np.savez(sys.argv[2],v=V,f=F.astype(np.int32),l=z["l"])

"""corners closer than 3 um pushed 6 um apart (rounded 3MF coordinates never coincide); keeps cap. jit.py IN OUT"""
import sys,numpy as np
z=np.load(sys.argv[1]); V=z["v"].astype(float).copy(); F=z["f"].astype(np.int64); rg=np.random.default_rng(1); e=np.unique(np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1),axis=0)
for k in range(30):
    b=e[np.linalg.norm(V[e[:,0]]-V[e[:,1]],axis=1)<.003]
    if not len(b): break
    i=np.unique(b[:,0]); s=rg.normal(size=(len(i),3)); s*=.006/np.linalg.norm(s,axis=1)[:,None]; s[V[i,2]<.05,2]=0; V[i]+=s; print("pass",k,"short edges",len(b))
np.savez(sys.argv[2],v=V,f=F.astype(np.int32),l=z["l"],cap=z["cap"])

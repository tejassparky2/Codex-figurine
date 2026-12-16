"""small unprotected colour pieces (< 0.25 mm2) -> the colour around them.  p1_specks.py IN OUT"""
import sys, numpy as np
from scipy import sparse; from scipy.sparse.csgraph import connected_components as CC
z=dict(np.load(sys.argv[1])); V,F,L=z["v"],z["f"].astype(np.int64),z["l"].astype(int).copy(); n=len(F)
a=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2; c=V[F].mean(1)
e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); fi=np.tile(np.arange(n),3); o=np.lexsort((e[:,1],e[:,0])); A,B=fi[o][::2],fi[o][1::2]
el=np.linalg.norm(V[e[o][::2,0]]-V[e[o][::2,1]],axis=1)
for it in range(3):
    s=L[A]==L[B]; k,cc=CC(sparse.coo_matrix((np.ones(s.sum()),(A[s],B[s])),shape=(n,n)),directed=False)
    ar=np.bincount(cc,a,k); small=ar<.25; 
    if "protect" in z and len(z["protect"])==n: small&=~(np.bincount(cc,z["protect"]*a,k)>.5*ar)
    d=~s; W=np.zeros((k,5)); np.add.at(W,(cc[A[d]],L[B[d]]),el[d]); np.add.at(W,(cc[B[d]],L[A[d]]),el[d])
    lab=np.zeros(k,int); lab[cc]=L; ch=small&(W.sum(1)>0); 
    if it==0:
        cen=np.c_[[np.bincount(cc,c[:,i]*a,k) for i in range(3)]].T/ar[:,None]
        for i in np.argsort(-ar*ch)[:15]: print(np.round(cen[i],1),round(ar[i],3),lab[i],"->",W[i].argmax())
    print(it,"pieces",k,"changed",int(ch.sum()),"mm2",round(ar[ch].sum(),2)); m=ch[cc]; L[m]=W[cc[m]].argmax(1)
    if not ch.any(): break
z["l"]=L.astype(z["l"].dtype); np.savez(sys.argv[2],**z)

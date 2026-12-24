"""h4_mouth.py : no black inside the mouth (RULES 4.3, owner 2026-12-24 "you never black on face"): the two corner pockets (2.5 + 1.4 mm2, black since teeth_fill --corner black) become white like the teeth beside them."""
import numpy as np; from scipy import sparse; from scipy.sparse.csgraph import connected_components as cc; J='projects/coder_six_arms_order55/ready/v5/'
z=np.load(J+'n3.npz'); V,F,L=z['v'],z['f'].astype(np.int64),z['l'].astype(int).copy(); C=V[F].mean(1); T=V[F].astype(float); A=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)/2
b=np.flatnonzero((L==1)&(np.abs(C[:,0])<9)&(C[:,1]<-7)&(C[:,2]>100)&(C[:,2]<103.5)); G=F[b]; e=np.sort(np.r_[G[:,[0,1]],G[:,[1,2]],G[:,[2,0]]],1); k=e[:,0]*len(V)+e[:,1]; o=np.argsort(k,kind='stable'); s=k[o][1:]==k[o][:-1]; t=np.tile(np.arange(len(b)),3)[o]; n,g=cc(sparse.coo_matrix((np.ones(s.sum()),(t[:-1][s],t[1:][s])),shape=(len(b),)*2),directed=False)
for j in range(n):
    q=b[g==j]; c=C[q]
    if A[q].sum()<4 and c[:,2].max()<102.9 and c[:,1].min()>-9.6: L[q]=2; print('white:',round(A[q].sum(),2),'mm2 at',c.mean(0).round(1))
np.savez(J+'n4.npz',v=z['v'],f=z['f'],l=L.astype(np.int16))

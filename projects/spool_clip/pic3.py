"""pic3.py IN.npz(three clips from kit_mix) OUT.npz : the three stood up side by side, without the peel-off foot"""
import sys, numpy as np
z=np.load(sys.argv[1]); v,f,l=z['v'],z['f'],z['l']; c=v[f].mean(1); k=np.round(c[:,0]/20).astype(int); q=np.c_[v[:,2],v[:,0],v[:,1]][f].copy()
for i in range(3): q[k==i,:,0]+=i*17; q[k==i,:,1]-=i*20
ks=~((v[f][:,:,2].max(1)<.21)); q=q[ks].reshape(-1,3); np.savez(sys.argv[2],v=q,f=np.arange(len(q)).reshape(-1,3).astype(np.int32),l=l[ks])

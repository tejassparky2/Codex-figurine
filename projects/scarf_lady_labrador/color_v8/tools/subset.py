"""subset.py IN OUT labels x0,x1,y0,y1,z0,z1 : keep only faces of these labels inside the box (look at hidden sides of a hand, handle ...)"""
import sys, numpy as np
d=np.load(sys.argv[1],allow_pickle=True);V,F,L=d['v'],d['f'],d['l'];b=np.array(list(map(float,sys.argv[4].split(','))));c=V[F].mean(1)
k=np.isin(L,list(map(int,sys.argv[3].split(','))))&((c>=b[::2])&(c<=b[1::2])).all(1);u,i=np.unique(F[k],return_inverse=True)
np.savez(sys.argv[2],v=V[u],f=i.reshape(-1,3),l=L[k]);print(k.sum(),V[u].min(0),V[u].max(0))

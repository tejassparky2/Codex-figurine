"""show.py : render copy of the car with sharp edges kept sharp (corner normals only shared between faces that meet at < 32 deg), so long thin faces do not smear in the picture."""
import numpy as np,sys
W='projects/man_on_white_suv/car/w/'; z=np.load(W+(sys.argv[1] if len(sys.argv)>1 else 'car.npz')); v,f,l=z['v'],z['f'],z['l']
_,u=np.unique(np.round(v/1e-3).astype(np.int64),axis=0,return_inverse=True); fu=u.reshape(-1)[f]; n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); a=np.linalg.norm(n,axis=1,keepdims=True); k=a[:,0]>1e-9; f,l,fu,n,a=f[k],l[k],fu[k],n[k],a[k]; n/=a
c=fu.reshape(-1); fi=np.repeat(np.arange(len(f)),3); o=np.argsort(c,kind='stable'); c,fi=c[o],fi[o]; st=np.flatnonzero(np.r_[True,c[1:]!=c[:-1]]); en=np.r_[st[1:],len(c)]; grp=np.zeros(len(c),np.int64); g=0
for s,e in zip(st,en):
    N=n[fi[s:e]]; L=l[fi[s:e]]; left=list(range(e-s))
    while left:
        i=left[0]; m=[j for j in left if N[i]@N[j]>.85 and L[i]==L[j]]; grp[s+np.array(m)]=g; g+=1; left=[j for j in left if j not in m]
inv=np.zeros(len(c),np.int64); inv[o]=grp; F=inv.reshape(-1,3); V=np.zeros((g,3)); V[inv]=v[f].reshape(-1,3); np.savez(W+'r.npz',v=V,f=F,l=l); print(len(v),'->',g)

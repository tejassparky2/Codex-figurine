"""small wrong-colour pieces on the visible side of the bride after the joint cut: label islands < 1.5 mm2 (not white / red, not glue) take the colour round them"""
import numpy as np; from scipy import sparse; from scipy.sparse.csgraph import connected_components as cc
W="projects/couple_bust_glasses_saree/ready/work/"; z=dict(np.load(W+"b10.npz")); v,f,l=z["v"],z["f"],z["l"].astype(int); a=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)/2; n=len(f)
e=np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],1); t=np.tile(np.arange(n),3); o=np.lexsort((e[:,1],e[:,0])); e,t=e[o],t[o]; k=(e[1:]==e[:-1]).all(1); x,y=t[:-1][k],t[1:][k]; L=np.linalg.norm(v[e[:-1][k][:,0]]-v[e[:-1][k][:,1]],axis=1)
cap=z["cap"].astype(bool); g=z["brush_gold"]>0; s=l[x]==l[y]; q=cc(sparse.coo_matrix((np.ones(s.sum()),(x[s],y[s])),(n,n)),directed=False)[1]; A=np.bincount(q,a); vis=np.bincount(q,a*~cap); tot=0
for c in np.flatnonzero((A<1.5)&(vis>.02)):
    m=q==c; li=l[m][0]
    if li in (2,7): continue
    w=np.zeros(8); b=(m[x]!=m[y]); np.add.at(w,np.where(m[x[b]],l[y[b]],l[x[b]]),L[b]); new=int(w.argmax()); ce=(v[f[m]].mean(1)*a[m][:,None]).sum(0)/a[m].sum()
    if A[c]>.1: print(li,"->",new,"mm2",A[c].round(2),"at",ce.round(1))
    l[m]=new; tot+=A[c]
z["l"]=l.astype(z["l"].dtype); np.savez(W+"b11.npz",**z); print("changed mm2",round(tot,2))

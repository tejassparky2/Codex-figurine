"""the neck: smallest flat cut that really separates the head from the body, planes through a grid of points x 400 directions; every candidate is
PROVED by cutting the mesh along it (a cut through the chin leaves one piece).  neck3.py NPZ OUT.jpg"""
import sys,numpy as np; A=sys.argv; src=open(A[0].replace("neck3","necks")).read().split("def small(")[0].replace("H=300","H=700").replace("if min(y.min()","if False and min(y.min()"); sys.argv=["x",A[1]]; exec(src)
V=m.vertices; F=m.faces; import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components as cc
head=((V-[-27.5*1.2,-27.7*1.2,105.1*1.2-2])**2).sum(1).argmin(); body=((V-[60,10,0.1])**2).sum(1).argmin(); hand=((V-[-45,-12,0.1])**2).sum(1).argmin()
def separates(p,n,r):
    d=(V-p)@n; rad=np.linalg.norm(V-p-np.outer(d,n),axis=1); up=d>0; e=np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]; cut=(up[e[:,0]]!=up[e[:,1]])&(rad[e[:,0]]<r); e=e[~cut]
    k=cc(sp.coo_matrix((np.ones(len(e),bool),(e[:,0],e[:,1])),shape=(len(V),)*2))[1]; return k[head]!=k[body] and k[head]!=k[hand]
rg=np.random.default_rng(0); D=rg.normal(size=(400,3)); D/=np.linalg.norm(D,axis=1)[:,None]; D=D[(D@[-.5,0,.86])>.5]
res=[]
for p in [np.array([-19+i,-2+j,79+k],float) for i in(-4,0,4) for j in(-5,0,5) for k in(-4,0,4)]:
    for n in D:
        q=sec(p,n,.2)
        if q and q[0]>60: res.append((q[0],q[1],q[2],q[3],n))
res.sort(key=lambda r:r[0]); print(len(res),"cuts tried")
for r in res[:400]:
    if separates(r[3],r[4],r[2]*.75): print(f"NECK: {r[0]:.0f} mm2, {r[1]:.1f} x {r[2]:.1f} mm, centre {r[3].round(1).tolist()}, axis {r[4].round(3).tolist()} (cut proved: head comes off)"); break
else: print("no separating cut in the first 400")

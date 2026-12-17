"""part map -> islands under 1.2 mm2 merged, black under the shirt hem -> white / shorts.  b1_body.py"""
import numpy as np; from common import *
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
z=np.load(W+"pm.npz"); v=z["v"].astype(float); f=z["f"].astype(np.int64); l=z["l"].astype(int).copy(); rgb=z["frgb"]; c=v[f].mean(1); x,y,h=c.T
A=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)/2
fa=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); fa.sort(1); ix=np.tile(np.arange(len(f)),3); k=fa[:,0]*len(v)+fa[:,1]; o=np.argsort(k,kind="stable"); s=k[o]; e=np.where(s[1:]==s[:-1])[0]; a,b=ix[o][e],ix[o][e+1]; ln=np.linalg.norm(v[fa[o][e][:,0]]-v[fa[o][e][:,1]],axis=1)
for it in range(8):
    m=l[a]==l[b]; n,cc=connected_components(coo_matrix((np.ones(m.sum()),(a[m],b[m])),shape=(len(f),)*2),directed=False); ar=np.bincount(cc,A); zc=np.bincount(cc,A*h)/ar; xc=np.bincount(cc,A*x)/ar; hem=(l==1)&(ar[cc]<30)&(abs(zc[cc]-43)<3.5)&(xc[cc]>2)&(xc[cc]<24); sm=(ar[cc]<1.2)|hem
    if it==0:
        for q in np.argsort(-ar)[:60]:
            if ar[q]>1.2: i=np.flatnonzero(cc==q); print(N[l[i[0]]],ar[q].round(1),c[i].mean(0).round(1),"HEM" if hem[i[0]] else "")
    if not sm.any(): break
    q=(l[a]!=l[b]); B=np.zeros((n,len(N))); np.add.at(B,(cc[a[q]],l[b[q]]),ln[q]); np.add.at(B,(cc[b[q]],l[a[q]]),ln[q]); l[sm]=B.argmax(1)[cc][sm]
for i,nm in enumerate(N): print(nm,A[l==i].sum().round(1))
np.savez(W+"b1.npz",v=z["v"],f=z["f"],l=l.astype(np.int16),frgb=rgb,protect=np.zeros(len(f),bool))

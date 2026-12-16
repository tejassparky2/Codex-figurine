"""Upright saint files: support blockers (paint_supports="8") on what shows from the front: outer faces that face forward/sideways/up
(n_y < 0.2, n_z > -0.5: face, hands, chest, cloth, snake faces) and the snakes' orange/white lips.  Hidden undersides that start in the air
(jaw, earlobes, forearm, flower tips, black chins) stay open.  Pin-hole blockers already in the file are kept.
usage: block_visible.py IN.3mf PART.npz OUT.3mf saint|cobra"""
import re,sys,zipfile,numpy as np
src,npz,dst,k=sys.argv[1:5]; z=np.load(npz); V,F,L=z['v'].astype(float),z['f'],z['l']; cap=z['cap'].astype(bool)|z['base'].astype(bool)
zi=zipfile.ZipFile(src); N=[n for n in zi.namelist() if n.startswith('3D/Objects/') and n.endswith('.model')][0]; b=zi.read(N); i=b.index(b'</vertices>')
VV=np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',b[:i]),float); P=b[i:].split(b'<triangle '); FF=np.array([re.search(rb'v1="(\d+)" v2="(\d+)" v3="(\d+)"',q).groups() for q in P[1:]],np.int64)
assert len(FF)==len(F); X=VV-(VV.min(0)-V.min(0)); e=np.abs(X[FF].mean(1)-V[F].mean(1)).max(); print('face order check %.4f mm'%e); assert e<.01
T=V[F]; n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); a=np.linalg.norm(n,axis=1)/2; n/=2*a[:,None]+1e-30; c=T.mean(1)
tl=np.radians(float(sys.argv[5]) if len(sys.argv)>5 else 0); up=n[:,2]*np.cos(tl)+n[:,1]*np.sin(tl)
m=~cap&(up>-.5)&(n[:,1]<.2)
if len(sys.argv)>6:
    q=list(map(float,sys.argv[6].split(","))); bx=~cap&np.all((c>q[:3])&(c<q[3:]),axis=1); m|=bx; print("fold box blocked mm2",round(a[bx].sum(),1))
if k=='cobra': m|=~cap&np.isin(L,(1,3))&(c[:,2]>95)&(n[:,1]<.2)
from scipy.spatial import cKDTree
if len(sys.argv)>7: m&=np.linalg.norm(c-np.array(list(map(float,sys.argv[7].split(',')))),axis=1)>2.5
old=np.array([b'paint_supports="8"' in q for q in P[1:]]); print('pin-hole blockers kept',int(old.sum()),'| new blockers %d faces %.0f mm2'%(m.sum(),a[m].sum()))
for j in np.flatnonzero(m&~old): P[j+1]=b'paint_supports="8" '+re.sub(rb' ?paint_supports="[^"]*"',b'',P[j+1])
with zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED) as zo:
    for t in zi.infolist(): zo.writestr(t,b[:i]+b'<triangle '.join(P) if t.filename==N else zi.read(t.filename))

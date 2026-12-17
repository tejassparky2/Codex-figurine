# leak-fixed paint + solid spots into the READY file (supports, blockers, pauses, settings, place stay)
PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe
$PY - <<'P'
import numpy as np
n=np.load("leak/final0.npz"); o=np.load("gold_fix/k1.npz"); assert np.allclose(n["v"][:len(o["v"])],o["v"],atol=1e-6)
v=n["v"].astype(float).copy(); v[:len(o["v"])]=o["v"]; p=n["cap"].astype(np.int64); f=n["f"]; l=n["l"]; z=v[f][:,:,2]
A=lambda V,F:np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
a=np.bincount(p,A(v,f),minlength=len(o["f"])); b=A(o["v"].astype(float),o["f"]); print("parent area error max",abs(a-b).max()," share with parts missing",(abs(a-b)>1e-3).sum())
for k,nm in enumerate("skin black white gold yellow green".split()): q=z[l==k]; print(nm,q.min().round(2),q.max().round(2))
g=z[l==5]; print("green below 90 max",g[g[:,0]<90].max().round(2),"above min",g[g[:,0]>90].min().round(2))
np.savez("leak/final.npz",v=v,f=f,l=l,parent=p)
P
$PY ../../scripts/patch3mf.py gold_fix/kr_new.3mf gold_fix/k1.npz leak/final.npz leak/kr_p.3mf
$PY ../martial_girl_kick/ready/solid_boxes.py leak/kr_p.3mf leak/kr_s.3mf leak/final.npz 'flute low=-1.8,-6.4,46.7/19.7,14,30.7/3.3,3.3,23' 'flute top=11.2,-2.6,57.2/24.4,6.6,20.6/3.3,3.3,23' 'wrist=19.1,-8.4,36/.92,.39,.03/6.5,6.5,7' 'feather=5.8,-3.6,119/0,0,1/11,4.2,11'

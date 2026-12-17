"""boxes.py PART.npz TILTED.3mf NAME: line 1 = lens box (object coords) or '-', line 2 = solid neck band (plate z)"""
import sys, re, zipfile, numpy as np
z=np.load(sys.argv[1]); V=z["v"]; zi=zipfile.ZipFile(sys.argv[2]); n=sys.argv[3]; nm=[q for q in zi.namelist() if q.startswith("3D/Objects/") and q.endswith(".model")][0]
Vo=np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',zi.read(nm)),float); off=Vo.min(0)-V.min(0); assert np.allclose(np.ptp(Vo,axis=0),np.ptp(V,axis=0),atol=.03)
lo=np.array([-50.5,-20,83.5])+off; hi=np.array([-23.5,-10,95.5])+off; print(" ".join(f"{a:.2f} {b:.2f}" for a,b in zip(lo,hi)) if n=="boy" else "-")
t=np.radians(-45); c,s=np.cos(t),np.sin(t); rz=lambda y,q: s*y+c*q; z0=(s*V[:,1]+c*V[:,2]).min(); y,q=dict(boy=(0,77.5),dad=(0,102),mom=(0,96),girl=(-8,57))[n]; p=rz(y,q)-z0; print(f"{p-4.5:.1f}:{p+4.5:.1f}")

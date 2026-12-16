"""line 1 = lens-blocker box in the object coords of the tilted file, line 2 = solid band (plate z) over the three necks"""
import sys, re, zipfile, numpy as np
z=np.load(sys.argv[1]); V=z["v"]; zi=zipfile.ZipFile(sys.argv[2]); nm=[n for n in zi.namelist() if n.startswith("3D/Objects/") and n.endswith(".model")][0]
Vo=np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',zi.read(nm)),float); off=Vo.min(0)-V.min(0); print("size object",np.ptp(Vo,axis=0),"npz",np.ptp(V,axis=0),file=sys.stderr)
assert np.allclose(np.ptp(Vo,axis=0),np.ptp(V,axis=0),atol=.02)
lo=np.array([-37.5,-20.5,119.5])+off; hi=np.array([-12.6,-11.5,132])+off; print(" ".join(f"{a:.2f} {b:.2f}" for a,b in zip(lo,hi)))
t=np.radians(-45); c,s=np.cos(t),np.sin(t); rz=lambda y,q: s*y+c*q; z0=(s*V[:,1]+c*V[:,2]).min()
necks=[(0,112),(0,104),(0,110)]; p=[rz(y,q-.8)-z0 for y,q in necks]; print(f"{min(p)-4.5:.1f}:{max(p)+4.5:.1f}")

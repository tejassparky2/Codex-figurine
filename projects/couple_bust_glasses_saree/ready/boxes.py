"""boxes.py PART.npz FILE.3mf x0 x1 y0 y1 z0 z1 : model box -> the file's object coordinates"""
import sys, re, zipfile, numpy as np
V=np.load(sys.argv[1])["v"]; zi=zipfile.ZipFile(sys.argv[2]); n=[n for n in zi.namelist() if n.startswith("3D/Objects/") and n.endswith(".model")][0]
Vo=np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',zi.read(n)),float); assert np.allclose(np.ptp(Vo,axis=0),np.ptp(V,axis=0),atol=.02); o=Vo.min(0)-V.min(0); b=np.array([float(q) for q in sys.argv[3:9]]).reshape(3,2)+o[:,None]; print(" ".join("%.2f"%q for q in b.ravel()))

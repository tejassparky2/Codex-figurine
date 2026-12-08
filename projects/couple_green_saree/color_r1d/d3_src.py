"""render with src<0 fill blue (7), src -2 restored magenta (8): d3_src.py part.npz out.png a b half views"""
import sys, numpy as np
sys.path.insert(0, __import__("os").path.dirname(__file__))
import r1d, rv
z = r1d.load(sys.argv[1], "groom")
L = z["l"].astype(np.int16).copy(); L[(z["src"] == -1) & ~z["cap"]] = 7; L[z["src"] == -2] = 8
lk = rv.Look(z["V"], z["f"], L)
views = [tuple(int(t) for t in v.split(":")) for v in sys.argv[6].split(",")]
t = r1d.face_shots(lk, "groom", views, half=float(sys.argv[5]), W=420, ab=(float(sys.argv[3]), float(sys.argv[4])), modes=("grey", "flat"))
rv.grid(t, 4).save(sys.argv[2])

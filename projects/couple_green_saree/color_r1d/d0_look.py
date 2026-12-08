"""diagnostic: groom face, fill faces shown blue.  usage: d0_look.py part.npz out.png [half]"""
import sys
import numpy as np
sys.path.insert(0, __import__("os").path.dirname(__file__))
import r1d, rv
z = r1d.load(sys.argv[1], "groom")
L = z["l"].astype(np.int16).copy()
fill = (z["src"] < 0) & ~z["cap"]
L2 = L.copy(); L2[fill] = 7
lk = rv.Look(z["V"], z["f"], L2)
half = float(sys.argv[3]) if len(sys.argv) > 3 else 6.0
tiles = r1d.face_shots(lk, "groom", r1d.FACE_VIEWS, half=half, modes=("grey", "flat"))
lk.set_labels(L)
tiles2 = r1d.face_shots(lk, "groom", r1d.FACE_VIEWS, half=half, modes=("flat",), tag="real ")
out = []
for i in range(len(r1d.FACE_VIEWS)):
    out += [tiles[2 * i], tiles[2 * i + 1], tiles2[i]]
rv.grid(out, 6).save(sys.argv[2]); print("wrote", sys.argv[2], "fill faces", int(fill.sum()))

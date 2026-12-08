import sys, numpy as np
sys.path.insert(0, __import__("os").path.dirname(__file__))
import r1d, rv
p = np.load(r1d.JOBD / "color_r1/parts/groom_prefuse.npz")
V = p["v"].astype(float) + [0, 0, 1.0]
lk = rv.Look(V, p["f"], p["l"])
t = r1d.face_shots(lk, "groom", [(60, 0), (-60, 0), (90, 0), (-90, 0)], half=6, W=420, ab=(0, 0), modes=("grey",), tag="prefuse ")
fz = np.load(r1d.JOBD / "color_r1/parts/groom_fill.npz")
lk2 = rv.Look(fz["v"].astype(float) + [0, 0, 1.0], fz["f"], np.zeros(len(fz["f"]), np.int16))
t += r1d.face_shots(lk2, "groom", [(60, 0), (-60, 0), (90, 0), (-90, 0)], half=6, W=420, ab=(0, 0), modes=("grey",), tag="fill ")
rv.grid(t, 4).save(sys.argv[1])

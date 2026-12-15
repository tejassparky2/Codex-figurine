"""r8: rank pot insertion directions over the WHOLE path (sub-assembly: saint only).  Score = sum over t (1.5 mm steps to
the clear point, max 36 mm) of overlap(pot + t d, saint) * 1.5 ~ swept volume to carve; also t_clear.  usage: r8_potdirs.py POT SAINT"""
import sys, json, time
import numpy as np, manifold3d as m3
t0 = time.time(); P = np.load(sys.argv[1]); S = np.load(sys.argv[2])
mk = lambda z: m3.Manifold(m3.Mesh(vert_properties=np.array(z["v"], np.float32, order="C"), tri_verts=np.array(z["f"], np.uint32, order="C")))
Mp = mk(P); lo = P["v"].min(0) - 38; hi = P["v"].max(0) + 38
Ms = mk(S) ^ m3.Manifold.cube(tuple((hi - lo).tolist())).translate(tuple(lo.tolist()))
n = 64; i = np.arange(n) + 0.5; phi = np.arccos(1 - 2 * i / n); th = np.pi * (1 + 5 ** 0.5) * i
D = np.c_[np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)]
res = []
for d in D:
    ov = [(Mp.translate(tuple((t * d).tolist())) ^ Ms).volume() for t in np.arange(1.5, 36.01, 1.5)]
    ov = np.array(ov); tc = float(1.5 * (np.flatnonzero(ov > 1e-3)[-1] + 2)) if (ov > 1e-3).any() else 0.0
    res.append({"d": np.round(d, 3).tolist(), "score_mm3": round(float(ov.sum() * 1.5), 1), "t_clear": tc, "ov_at_1.5": round(float(ov[0]), 2)})
res.sort(key=lambda r: r["score_mm3"])
print(json.dumps(res[:8])); json.dump(res, open("r8_potdirs.json", "w"), indent=1); print(round(time.time() - t0, 1), "s")

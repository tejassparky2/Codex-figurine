"""tseg2: which outer faces would carry supports (steeper than 40 deg from vertical overhang = slope < 40 deg to the plate, or first island) per tilt; front-facing / side / back / hidden (glue, base) mm2"""
import sys, numpy as np, json
sys.path[:0] = ["..", "../tools", "../../../../../scripts"]; import meshops
rep = {}
for k in ("saint", "cobra", "pot"):
    z = np.load(f"f_{k}.npz"); v = z["v"].astype(float); f = z["f"].astype(np.int64); n, a = meshops.face_normals_areas(v, f); cap = z["cap"].astype(bool) | z["base"].astype(bool)
    for t in (0, -15, -30, -45, -60, -75, -90):
        r = np.radians(t); R = np.array([[1, 0, 0], [0, np.cos(r), -np.sin(r)], [0, np.sin(r), np.cos(r)]]); m = n @ R.T; vz = (v @ R.T)[:, 2]; cz = vz[f].mean(1) - vz.min(); ov = (m[:, 2] < -np.cos(np.radians(40))) & (cz > 0.3)
        fr = n[:, 1] < -0.2; bk = n[:, 1] > 0.2; o = ~cap; rep[f"{k} {t}"] = {"front": round(float(a[ov & o & fr].sum())), "side/under": round(float(a[ov & o & ~fr & ~bk].sum())), "back": round(float(a[ov & o & bk].sum())), "hidden": round(float(a[ov & cap].sum())), "height": round(float(vz.max() - vz.min()), 1)}
        print(k, t, rep[f"{k} {t}"])
json.dump(rep, open("overhang.json", "w"), indent=1)

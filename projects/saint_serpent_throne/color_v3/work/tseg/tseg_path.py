"""tseg: can the saint be put in place?  Overlap volume of (saint moved by t*d) with the cobra part for t = 0.5 .. 40 mm along
candidate removal directions (the reverse is the way in): up, forward (-y), up+forward, glue_fit's best, and the 26-direction
grid.  Reports, per direction, the overlap at 2 / 5 / 10 / 20 mm, the travel until clear, and where it collides at 5 mm
(largest overlap pieces: volume + centre).  usage: tseg_path.py SAINT COBRA OUT.json [dx,dy,dz ...]"""
import sys, json
import numpy as np, manifold3d as m3
mk = lambda z: m3.Manifold(m3.Mesh(vert_properties=np.array(z["v"], np.float32, order="C"), tri_verts=np.array(z["f"], np.uint32, order="C")))
S = mk(np.load(sys.argv[1])); C = mk(np.load(sys.argv[2])); out = sys.argv[3]
D = {"up": (0, 0, 1), "forward(-y)": (0, -1, 0), "up+forward": (0, -0.7071, 0.7071), "back(+y)": (0, 1, 0)}
for i, s in enumerate(sys.argv[4:]): D[f"extra{i}:{s}"] = tuple(float(x) for x in s.split(","))
g = [(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if (a, b, c) != (0, 0, 0)]
rep = {}
for nm, d in list(D.items()) + [(f"grid{x}", x) for x in g]:
    d = np.array(d, float); d /= np.linalg.norm(d)
    ts = [2, 10, 40] if nm.startswith("grid") else [0.5, 1, 2, 5, 10, 20, 30, 40]; ov = [(S.translate(tuple((t * d).tolist())) ^ C).volume() for t in ts]
    clear = next((t for t, o in zip(ts, ov) if o < 0.05 and all(oo < 0.05 for oo in ov[ts.index(t):])), None)
    r = {"d": np.round(d, 3).tolist(), "overlap_mm3": {str(t): round(o, 2) for t, o in zip(ts, ov)}, "clear_after_mm": clear}
    if not nm.startswith("grid"):
        I = S.translate(tuple((5 * d).tolist())) ^ C; ps = sorted(I.decompose(), key=lambda p: -p.volume())[:4]
        r["blocks_at_5mm"] = [[round(p.volume(), 2), np.round(np.asarray(p.to_mesh().vert_properties)[:, :3].mean(0), 1).tolist()] for p in ps]
    rep[nm] = r
best = sorted(rep.items(), key=lambda kv: kv[1]["overlap_mm3"]["10"])[:5]
rep["best_by_overlap_at_10mm"] = [[k, v["d"], v["overlap_mm3"]["10"], v["clear_after_mm"]] for k, v in best]
print(json.dumps({k: v for k, v in rep.items() if not k.startswith("grid")}, indent=0)); json.dump(rep, open(out, "w"), indent=1)

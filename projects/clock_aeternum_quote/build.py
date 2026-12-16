"""Rough Aeternum clock (quote only): clock.glb from Forma (250 mm) -> 200 mm, 4 plates, painted 3MF parts."""
import trimesh, numpy as np, subprocess, sys
sc = trimesh.load("clock.glb", force="scene"); P = {}
for n in sc.graph.nodes_geometry:
    T, g = sc.graph[n]; m = sc.geometry[g].copy(); m.apply_transform(T); P[n.split(".")[0]] = m
allv = np.vstack([m.vertices for m in P.values()]); e = np.ptp(allv, axis=0); print(list(P), "raw size", e)
up = int(np.argmin(e)); k = 200 / np.delete(e, up).max()
def get(n):
    v = P[n].vertices * k; v = np.c_[v[:, 0], -v[:, 2], v[:, 1]] if up == 1 else v; return v, P[n].faces
W, B, R = 0, 1, 2; TOP = {"logo", "slashes", "ticks", "title", "racing"}
plates = {"1_housing": {"housing": R}, "2_bezel": {"bezel": W, "blocks": W, "accents": R},
          "3_dial": {"dial": W, "logo": R, "slashes": B, "ticks": B, "title": B, "racing": R}, "4_ring_hands": {"inner_ring": R, "hand_h": R, "hand_m": R}}
for nm, d in plates.items():
    V, F, L, o = [], [], [], 0
    for n, c in d.items():
        v, f = get(n); v = v.copy()
        if nm.startswith("4"): v[:, 2] -= v[:, 2].min()
        if n == "hand_h": v[:, 1] -= 22
        if n == "hand_m": v[:, 1] += 0
        V.append(v); F.append(f + o); L.append(np.full(len(f), c)); o += len(v)
    V = np.vstack(V); V[:, 2] -= V[:, 2].min(); F = np.vstack(F); L = np.concatenate(L); print(nm, np.ptp(V, axis=0).round(1))
    np.savez(nm + ".npz", v=V, f=F.astype(np.int32), l=L.astype(np.int8))
    subprocess.run([sys.executable, "../../scripts/export_paint.py", nm + ".npz", nm + ".3mf", "--palette", "#FFFFFF,#0E0E10,#BB1D11", "--no-gate"], check=True, capture_output=True)

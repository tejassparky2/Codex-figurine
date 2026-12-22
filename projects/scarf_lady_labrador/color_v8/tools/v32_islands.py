"""v32_islands.py MESH [--max mm2] [--fix OUT --keep i,j,..] [--boxes "x0,x1,y0,y1,z0,z1;..."]
Every connected one-colour island smaller than --max: id, label, area, centre, main neighbour label. --fix gives islands
(only those with centre inside --boxes when given, minus --keep) the neighbour's colour, smallest first, until none is left."""
import argparse, numpy as np, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
A = argparse.ArgumentParser(); A.add_argument("mesh"); A.add_argument("--max", type=float, default=3.0); A.add_argument("--fix"); A.add_argument("--boxes"); A.add_argument("--keep", default="")
A.add_argument("--sheet"); A.add_argument("--set", default=""); A.add_argument("--show", type=float, default=0.1)
a = A.parse_args(); d = np.load(a.mesh, allow_pickle=True); V, F, L = d["v"].astype(float), d["f"].astype(np.int64), d["l"].astype(int).copy()
N = ["skin", "black", "white", "blue", "yellow", "grey", "cream", "pink"]
e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); fi = np.tile(np.arange(len(F)), 3)
k = e[:, 0] * len(V) + e[:, 1]; o = np.argsort(k, kind="stable"); k, fi = k[o], fi[o]; s = np.flatnonzero(k[1:] == k[:-1]); P = np.c_[fi[s], fi[s + 1]]
el = np.linalg.norm(V[k[s] // len(V)] - V[k[s] % len(V)], axis=1)
T = V[F]; ar = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2; C = T.mean(1)
B = [tuple(map(float, b.split(","))) for b in a.boxes.split(";")] if a.boxes else None
keep = [tuple(map(float, b.split(","))) for b in a.keep.split(";") if b]
def comps():
    m = L[P[:, 0]] == L[P[:, 1]]; n, c = connected_components(sp.coo_matrix((np.ones(m.sum()), (P[m, 0], P[m, 1])), (len(F),) * 2), directed=False)
    area = np.bincount(c, ar, n); cen = np.stack([np.bincount(c, ar * C[:, i], n) for i in range(3)], 1) / np.maximum(area, 1e-9)[:, None]
    q = ~m; w = sp.coo_matrix((np.r_[el[q], el[q]], (np.r_[c[P[q, 0]], c[P[q, 1]]], np.r_[L[P[q, 1]], L[P[q, 0]]])), (n, 8)).toarray()
    lab = np.zeros(n, int); lab[c] = L; return n, c, area, cen, w, lab
def ok(p): return (B is None or any(b[0] <= p[0] <= b[1] and b[2] <= p[1] <= b[3] and b[4] <= p[2] <= b[5] for b in B)) and not any(np.linalg.norm(p - np.array(q[:3])) < q[3] for q in keep)
n, c, area, cen, w, lab = comps(); sel = [i for i in np.argsort(-area) if area[i] < a.max and w[i].sum() > 0 and ok(cen[i])]
big = [i for i in sel if area[i] >= 0.03]; print(f"{len(sel)} islands < {a.max} mm2, {len(big)} of them >= 0.03 mm2")
for i in big[:120]: print(f"  {N[lab[i]]:6s} {area[i]:6.2f} mm2 in {N[w[i].argmax()]:6s} {w[i].max() / w[i].sum():4.0%} at {np.round(cen[i], 1).tolist()}")
if a.fix and a.set:   # "x,y,z=label;..." : the island centred there gets that label
    for t in a.set.split(";"):
        p, q = t.split("="); p = np.array([float(u) for u in p.split(",")]); dd = np.linalg.norm(cen - p, axis=1) + 1e3 * (area < 0.02); i = int(dd.argmin())
        print("set", N[lab[i]], round(float(area[i]), 2), "->", N[int(q)], f"({dd[i]:.2f} mm off)"); assert dd[i] < 0.5; L[c == i] = int(q)
    np.savez(a.fix, **{**{q: d[q] for q in d.files}, "l": L.astype(d["l"].dtype)})
elif a.fix:
    for it in range(8):
        sel = [i for i in range(n) if area[i] < a.max and w[i].sum() > 0 and ok(cen[i])]
        if not sel: break
        new = lab.copy()
        for i in sel: new[i] = w[i].argmax()
        L = new[c]; n, c, area, cen, w, lab = comps()
    print("changed faces", int((L != d["l"]).sum())); np.savez(a.fix, **{**{q: d[q] for q in d.files}, "l": L.astype(d["l"].dtype)})
import sys
from pathlib import Path
if a.sheet:   # paint | clay crop of every island from the angle that shows it best (px tells how much is visible at all)
    import cv2; ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
    from qa_az import render as RD
    PAL = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in ["#E6BAA8", "#1C1C20", "#F4F4F2", "#01387B", "#FFCC33", "#8C979D", "#D7CAAB", "#F1B3C0"]], float)
    n, c, area, cen, w, lab = comps(); sel = [i for i in np.argsort(-area) if a.show <= area[i] < a.max and w[i].sum() > 0 and ok(cen[i])]
    E = RD.EmbreeIds(V, F); E.scene; tiles = []   # whole scene once: ortho() then skips its per-call crop
    for q, i in enumerate(sel):
        p = cen[i]; r = max(2.0, 1.4 * np.sqrt(area[i])); best = (0, None)
        for el_ in (-40, 0, 35, 70):
            for y in range(0, 360, 30):
                ids, fr = RD.ortho(E, None, RD.view_dir(y, el_), p, r, r, 60 / r); m = ids >= 0; s_ = int((c[ids[m]] == i).sum())
                if s_ > best[0]: best = (s_, (y, el_))
        print(q, N[lab[i]], round(float(area[i]), 2), "in", N[w[i].argmax()], np.round(p, 1).tolist(), "view", best[1], f"seen {best[0] * (r / 60) ** 2:.2f} mm2")
        if best[1] is None: continue
        ids, fr = RD.ortho(E, None, RD.view_dir(*best[1]), p, r, r, 150 / r); m = ids >= 0; f = np.clip(ids, 0, None)
        nn = np.cross(V[F[f, 1]] - V[F[f, 0]], V[F[f, 2]] - V[F[f, 0]]); nn /= np.maximum(np.linalg.norm(nn, axis=-1, keepdims=True), 1e-12)
        ld = -fr["d"] + 0.4 * fr["u"] + 0.3 * fr["s"]; ld /= np.linalg.norm(ld); sh = np.clip(np.abs(nn @ ld), 0, 1) ** 1.5 * 0.75 + 0.25
        im = np.full(ids.shape + (3,), 255.0); im[m] = PAL[L[f[m]]] * sh[m, None]; cl = np.full(ids.shape + (3,), 255.0); cl[m] = 215 * sh[m, None]
        me = m & (c[f] == i); ed = me & ~(np.roll(me, 1, 0) & np.roll(me, -1, 0) & np.roll(me, 1, 1) & np.roll(me, -1, 1)); cl[ed] = (255, 0, 0)
        t = cv2.resize(np.hstack([im, cl]).astype(np.uint8), (500, 250)); cv2.putText(t, f"{q}: {area[i]:.2f}", (5, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 0, 0), 2); tiles.append(t)
    for s in range(0, len(tiles), 28):
        T_ = tiles[s:s + 28]; T_ += [np.zeros_like(T_[0])] * (-len(T_) % 4); cv2.imwrite(f"{a.sheet}_{s // 28}.jpg", np.vstack([np.hstack(T_[j:j + 4]) for j in range(0, len(T_), 4)])[..., ::-1])

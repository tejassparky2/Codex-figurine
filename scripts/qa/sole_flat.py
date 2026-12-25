"""sole_flat.py FILE.3mf|MESH.npz ... [--png OUT.jpg] [--h 4.0] : is every bottom that will be glued ONE flat plane: shoes, seats, knees?  (owner 2026-12-19 "let shoe be flat ... not up down like this", again 2026-12-23 "always make shoes like flat to glue not heals or 2 size"; 2026-12-24, Krishna would not glue, 3319 of 5627 mm2 touched: "make sure all gluing botton are flat to perfectly glue")
The model as it stands (a tilted print file is read without its tilt).  Per foot: outline = everything within --h mm of the floor; flat = what lies on the floor (first 0.1 mm); the rest of the outline (less a 0.8 mm rounded rim) is a hollow, an arch or a second level, with its height.
PASS = 88 % of that inner outline is on the floor and no hollow over 12 mm2.  Exit 1 = do not print it to glue it: pipeline/solecut.py flat_soles() fills it."""
import sys, zipfile, argparse, re, numpy as np, manifold3d as M; from pathlib import Path; sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]; import fast3mf
CS = M.CrossSection; RIM = .8; MINP = 88.; MAXG = 12.
def load(p):
    if str(p).endswith(".npz"): z = np.load(p); return z["v"].astype(float), z["f"].astype(np.int64)
    z = zipfile.ZipFile(p); best = None
    for n in z.namelist():
        if n.endswith(".model"):
            for b in z.read(n).split(b"<object ")[1:]:
                r = fast3mf.parse_mesh(b)
                if r is not None and len(r[1]) and (best is None or len(r[1]) > len(best[1])): best = r
    return np.asarray(best[0], float), np.asarray(best[1], np.int64)
def measure(V, F, h=4.):
    lo = V[:, 2].min(); k = V[F][:, :, 2].min(1) < lo + h + 6; m = M.Manifold(M.Mesh(vert_properties=np.array(V, np.float32, order="C"), tri_verts=np.array(F, np.uint32, order="C")))
    zs = [.1, .3, .6, 1., 1.5, 2., 2.6, 3.2, h]; S = [m.slice(float(lo + q)) for q in zs]; out = CS.batch_boolean(S, M.OpType.Add); feet = []
    for foot in out.decompose():
        if foot.area() < 25: continue
        foot = CS([p for p in foot.to_polygons() if .5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1)) > 0])      # holes of the outline filled
        inner = foot.offset(-RIM, M.JoinType.Round, 2, 32); on = S[0].offset(.12, M.JoinType.Round, 2, 32) ^ inner; gap = (inner - on).offset(-.35, M.JoinType.Round, 2, 32).offset(.35, M.JoinType.Round, 2, 32); g = sorted(gap.decompose(), key=lambda c: -c.area()); g = [c for c in g if c.area() > 2]; G = []
        for c in g:
            a0 = c.area(); hi = next((zs[i] for i in range(1, len(S)) if (c - S[i].offset(.15, M.JoinType.Round, 2, 32)).area() < .1 * a0), h); G.append((round(a0, 1), hi, [round(x, 1) for x in c.bounds()]))
        feet.append(dict(outline=foot, on=S[0] ^ foot, inner=inner.area(), flat=100 * on.area() / max(inner.area(), 1e-6), gaps=G, bounds=foot.bounds(), low=next((zs[i] for i in range(len(S)) if (S[i] ^ foot).area() > 2), h)))
    return feet, float(lo)
def lifted(V, F, feet, hmax=14., amin=30.):
    """[(mm2, height, box)] flat undersides that hang 0.3-14 mm over the floor beside the feet that stand on it: a shoe that does not touch the base (owner 2026-12-25 "always i want both shoes
    and everything should be same level which touches and glues base unless the design don't support it").  Only what is seen from below counts (nothing of the model under it)."""
    P = V[F]; z = P[:, :, 2] - V[:, 2].min(); n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); A = np.linalg.norm(n, axis=1) / 2; k = (z.min(1) > .3) & (z.max(1) < hmax) & (n[:, 2] < -.85 * 2 * A)
    if not k.any(): return []
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    T = F[k]; a, zz = A[k], z[k]; i = np.r_[T[:, 0], T[:, 1]]; j = np.r_[T[:, 1], T[:, 2]]; lab = connected_components(coo_matrix((np.ones(len(i)), (i, j)), shape=(len(V),) * 2), directed=False)[1][T[:, 0]]; w = np.bincount(lab, a); out = []
    floor = CS.batch_boolean([f["outline"].offset(1., M.JoinType.Round, 2, 32) for f in feet if f["on"].area() >= 8] or [CS()], M.OpType.Add).to_polygons(); import matplotlib.path as mp; paths = [mp.Path(p) for p in floor]
    for q in np.flatnonzero(w >= amin):
        m = lab == q; c = V[T[m]].mean(1)[:, :2]; free = ~np.logical_or.reduce([p.contains_points(c) for p in paths] or [np.zeros(len(c), bool)]); ar = a[m][free].sum()
        if ar >= amin: out.append((round(float(ar)), round(float(np.average(zz[m][free].mean(1), weights=a[m][free])), 1), [round(float(x)) for x in (*c[free].min(0), *c[free].max(0))]))
    return sorted(out, reverse=True)
def uneven(f):
    """why this part will not glue flat, or None"""
    if f["on"].area() < 8: return f"hangs {f['low']:.1f} mm over the floor ({f['outline'].area():.0f} mm2): fill it down (flat_soles(hang=100))" if f["outline"].area() >= 100 and f["low"] <= 3.2 else None
    g = f["gaps"][0] if f["gaps"] else None
    if f["flat"] < MINP or (g and g[0] > max(MAXG, .05 * f["inner"])): return f"{f['on'].area():.0f} of {f['outline'].area():.0f} mm2 on the floor" + (f", hollow {g[0]} mm2 up to {g[1]} mm" if g else "")
def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("files", nargs="+"); a.add_argument("--h", type=float, default=4.); a.add_argument("--png"); a = a.parse_args(); bad = 0; im = []
    for p in a.files:
        V, F = load(p); feet, lo = measure(V, F, a.h); print(Path(p).name)
        for i, f in enumerate(feet):
            air = f["on"].area() < 8; ok = not uneven(f); bad += not ok; print(f"  foot {i + 1} at {[round(x) for x in f['bounds']]}: {f['on'].area():.0f} of {f['outline'].area():.0f} mm2 on the floor, inner outline {f['flat']:.0f} % flat; " + ("no hollow" if not f["gaps"] else "hollows " + "; ".join(f"{g[0]} mm2 up to {g[1]} mm" for g in f["gaps"][:3])) + ("  ok" if ok and not air else "  (small, hangs over the floor)" if ok else "  NOT FLAT" + (" (hangs over the floor: fill it down)" if air else "")))
        up = lifted(V, F, feet); bad += len(up); print(f"  {sum(f['on'].area() >= 8 for f in feet)} bottom(s) on the floor" + "".join(f"; HANGS {h} mm over it: {ar} mm2 at {b}" for ar, h, b in up))
        if a.png and feet:
            import cv2; B = np.array([f["bounds"] for f in feet]); x0, y0 = B[:, :2].min(0) - 2; x1, y1 = B[:, 2:].max(0) + 2; s = 700 / max(x1 - x0, y1 - y0); I = np.full((int((y1 - y0) * s), int((x1 - x0) * s), 3), 255, np.uint8); q = lambda c: [np.round((w - [x0, y0]) * s).astype(np.int32) for w in c.to_polygons()]
            for f in feet: cv2.fillPoly(I, q(f["outline"]), (60, 60, 230)); cv2.fillPoly(I, q(f["on"]), (120, 200, 120))
            cv2.putText(I, Path(p).stem[:44], (6, 20), 0, .55, (0, 0, 0), 1); im.append(I)
    if im: import cv2; w = max(i.shape[1] for i in im); cv2.imwrite(a.png, np.vstack([cv2.copyMakeBorder(i, 0, 12, 0, w - i.shape[1], cv2.BORDER_CONSTANT, value=(255, 255, 255)) for i in im]))
    print("RESULT", "PASS" if not bad else f"FAIL {bad} foot/feet not flat"); return 1 if bad else 0
if __name__ == "__main__": sys.exit(main())

"""Selftest of scripts/beard_outline.py (designed beard / moustache outline).  Needs a GL context (ortho raster);
prints SKIP without one.  usage: python scripts/selftest_beard_outline.py"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import beard_outline as bo

ok_n = 0; bad = []


def check(name, cond, detail=""):
    global ok_n
    if cond: ok_n += 1
    else: bad.append(name)
    print(("PASS " if cond else "FAIL ") + name + (" " + str(detail) if detail else ""))


def sheet_mesh(y_off=0.0, step=0.05):
    xs = np.arange(-10, 10 + 1e-9, step); zs = np.arange(0, 10 + 1e-9, step); X, Z = np.meshgrid(xs, zs)
    Y = -0.3 * np.cos(X / 3.0) + y_off                      # symmetric about x = 0, faces -y
    V = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1); nx = len(xs); i = np.arange((len(zs) - 1) * nx).reshape(-1, nx)[:, :-1].ravel()
    F = np.vstack([np.stack([i, i + 1, i + nx], 1), np.stack([i + 1, i + nx + 1, i + nx], 1)])
    return V, F


def poly_area(P):
    x, y = P[:, 0], P[:, 1]; return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def inside(P, pts):
    from matplotlib.path import Path as MP
    return MP(P).contains_points(pts)


def main():
    # 1 spline through the control points, no loops
    cp = np.array([[-8, 3.0], [-6, 5.0], [-4, 3.0]]); s = bo.spline(cp)
    d = np.linalg.norm(s[:, None] - cp[None], axis=2).min(0)
    check("spline passes through every control point", d.max() < 1e-9, d.max())
    check("spline is monotone in u for monotone points", np.all(np.diff(s[:, 0]) > 0))
    sc = bo.spline(np.array([[0, 0], [2, 0], [2, 2], [0, 2.0]]), closed=True)
    check("closed spline returns to its start", np.linalg.norm(sc[0] - np.array([0, 0])) < 1e-9 and len(sc) == 4 * 24)
    try:
        V1, F1 = sheet_mesh(); bo.raster(V1, F1[:10], {"origin": [0, 0, 0], "right": [1, 0, 0], "up": [0, 0, 1], "normal": [0, -1, 0]}, [-1, 1, 0, 1], 10)
    except Exception as e:                                   # no GL context
        print("SKIP GL cases:", type(e).__name__, e); print(f"selftest_beard_outline: {ok_n} passed, {len(bad)} failed"); sys.exit(1 if bad else 0)
    V2, F2 = sheet_mesh(0.2); V3, F3 = sheet_mesh(2.0)       # hidden walls 0.2 mm and 2 mm behind the front
    V = np.vstack([V1, V2, V3]); F = np.vstack([F1, F2 + len(V1), F3 + len(V1) + len(V2)])
    C = V[F].mean(1); L = np.zeros(len(F), np.int64); L[C[:, 2] < 3.0] = 1
    L[(np.abs(C[:, 0] - 6) < 0.6) & (C[:, 2] > 3.2) & (C[:, 2] < 4.2)] = 2      # "teeth" inside the mirrored region
    layer = np.repeat([0, 1, 2], [len(F1), len(F2), len(F3)])
    spec = {"camera": {"origin": [0, 0, 0], "right": [1, 0, 0], "up": [0, 0, 1], "normal": [0, -1, 0]},
            "window": [-10, 10, 0, 10], "ppm": 40, "reach": 0.5, "mirror": {"origin": [0, 0, 0], "normal": [1, 0, 0]},
            "pairs": [["L", "R"]],
            "regions": [{"name": "L", "from": 0, "to": 1, "curve": cp.tolist(), "close": [[-4, 2.5], [-8, 2.5]]},
                        {"name": "R", "from": 0, "to": 1, "mirror_of": "L"}]}
    prot = np.zeros(len(F), bool); prot[(layer == 0) & (np.abs(C[:, 0] + 6) < 0.2) & (np.abs(C[:, 2] - 3.5) < 0.2)] = True
    L2, info, regs, _ = bo.apply(V, F, L, spec, prot, log=lambda *a: None)
    ch = L2 != L
    check("only label `from` changes, to label `to`", np.all(L[ch] == 0) and np.all(L2[ch] == 1))
    check("other labels untouched (white inside the region)", np.all(L2[L == 2] == 2) and (L == 2).sum() > 0)
    check("protected faces untouched", not ch[prot].any() and prot.sum() > 0)
    A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
    N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); Ap = 0.5 * np.abs(N[:, 1])          # projected area
    PL = regs[0]["poly"]; skinP = PL.copy()
    f0 = (layer == 0); want = f0 & (L == 0) & ~prot & inside(PL, C[:, [0, 2]])
    exp = Ap[want].sum(); got = Ap[ch & f0 & (C[:, 0] < 0)].sum()
    check("front area changed = designed polygon area (skin part) within 2 %", abs(got - exp) / exp < 0.02, (round(got, 3), round(exp, 3)))
    # edge accuracy: every changed front face within 1.5 px of the polygon, every deep-inside skin face changed
    from scipy.spatial import cKDTree
    dedge, _ = cKDTree(np.vstack([bo.spline(PL, n_per=40, closed=True)])).query(C[:, [0, 2]])
    outside_changed = ch & f0 & (C[:, 0] < 0) & ~inside(PL, C[:, [0, 2]])
    check("no changed face farther than 1.5 px outside the outline", (not outside_changed.any()) or dedge[outside_changed].max() < 1.5 / 40,
          float(dedge[outside_changed].max()) if outside_changed.any() else 0)
    deep = want & (dedge > 2.5 / 40)
    check("every skin face deep inside the outline changed", ch[deep].all(), int((~ch[deep]).sum()))
    # mirror: R is L reflected, the two changed sets match
    aL = A[ch & f0 & (C[:, 0] < 0)].sum(); aR = A[ch & f0 & (C[:, 0] > 0)].sum() + A[f0 & (L == 2)].sum() - A[prot].sum()
    check("mirrored region paints the same area (teeth and protect accounted)", abs(aL - aR) / aL < 0.03, (round(aL, 3), round(aR, 3)))
    check("mirror report of a mirrored pair ~ 0", info["mirror"]["L|R"]["max_mm"] < 0.06, info["mirror"])
    spec2 = dict(spec); spec2["regions"] = [spec["regions"][0], {"name": "R", "from": 0, "to": 1, "curve": [[4, 3.0], [6, 5.6], [8, 3.0]], "close": [[8, 2.5], [4, 2.5]]}]
    _, info2, _, _ = bo.apply(V, F, L, spec2, log=lambda *a: None)
    check("mirror report measures a 0.6 mm mismatch", 0.5 < info2["mirror"]["L|R"]["max_mm"] < 0.7, info2["mirror"])
    # hidden walls: 0.2 mm behind is labelled (no skin seam from the side), 2 mm behind is not
    check("hidden wall 0.2 mm behind the surface is painted too", Ap[ch & (layer == 1) & (C[:, 0] < 0)].sum() > 0.9 * exp)
    check("surface 2 mm behind is not touched", not ch[layer == 2].any())
    print(f"selftest_beard_outline: {ok_n} passed, {len(bad)} failed"); sys.exit(1 if bad else 0)


main()

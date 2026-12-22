"""f1_edge.py IN.npz OUT.npz SPEC_OUT.json LINES_OUT.json [UP_LO=0.22] [UP_HI=0.12] : r6b, "clay follows paint" on the lash lower edge.
Per eye (eye view of rt6): new band = the r6 band (rt_r6_lash.json) with its lower edge raised UP_LO mm (above the tooth stubs) and its upper
edge raised UP_HI mm, tapered to a point 0.8 mm before each end.  Black outside the new band near the lash (stubs, loose dashes at the outer
corner, the hook at the inner corner), not iris, not brow -> WHITE inside the opening (new lower edge .. lower lid line), else SKIN.
Skin specks in the strip just under the new edge -> white.  Writes the retouch spec (band, cut into triangles) and the 3D lines for clay_smooth."""
import sys, json, numpy as np
from matplotlib.path import Path as MP
from scipy.spatial import cKDTree
sys.path.insert(0, __file__.rsplit("f1_edge.py", 1)[0]); import e0
UPLO = float(sys.argv[5]) if len(sys.argv) > 5 else 0.22; UPHI = float(sys.argv[6]) if len(sys.argv) > 6 else 0.12
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); C = V[F].mean(1)
T = V[F]; A = .5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); em = e0.RD.EmbreeIds(V, F)
old = json.load(open(__file__.rsplit("f1_edge.py", 1)[0] + "rt_r6_lash.json")); spec, lines = [], {}
for k, q in zip("lr", old):
    E = e0.Eye(k); xy, zz = E.xyz(C); who = "right" if k == "l" else "left"; P = np.asarray(q["poly"]); n = len(P) // 2; up, lo = P[:n], P[n:][::-1]
    xs = np.arange(up[0, 0], up[-1, 0] + 1e-9, 0.02); hi = np.interp(xs, up[:, 0], up[:, 1]) + UPHI; l2 = np.interp(xs, lo[:, 0], lo[:, 1]) + UPLO
    mid = .5 * (hi + l2); half = np.maximum(.5 * (hi - l2), .1); s = np.minimum(xs - xs[0], xs[-1] - xs); half = half * np.clip((s - 0.15) / 0.8, 0, 1) ** .7
    keep = half > 0; poly = np.vstack([np.c_[xs, mid + half][keep], np.c_[xs, mid - half][keep][::-1]])[::3]; lo2 = mid - half
    iris = next(r for r in e0.RT if r["name"].startswith(f"her {who} eye") and "iris" in r["name"]); ins_ir = MP(np.asarray(iris["poly"], float)).contains_points(xy)
    al = E.lower; a0, a1 = al[0, 0], al[-1, 0]; m = (xs > a0) & (xs < a1); ext = np.vstack([np.c_[xs[m], lo2[m] + 0.02], al[::-1]]); ins_ext = MP(ext).contains_points(xy)
    inb = MP(poly).contains_points(xy); dold = cKDTree(e0.dense(np.vstack([P, P[:1]]))).query(xy)[0]; sg = -1 if k == "l" else 1; xo = xs[0] if k == "l" else xs[-1]
    uo = sg * (xy[:, 0] - xo); dash = (uo > -0.9) & (uo < 0.9) & (xy[:, 1] > -1.2) & (xy[:, 1] < 1.15)          # outer corner box (brow is above 1.15, hair past +0.9)
    near = (np.abs(zz) < 2.5) & ((dold < 0.9) | MP(P).contains_points(xy) | dash) & (np.abs(xy[:, 0]) < 4) & (np.abs(xy[:, 1]) < 2)
    b = near & (L == 1) & ~inb & ~ins_ir; w = b & ins_ext; sk = b & ~ins_ext
    below = np.interp(xy[:, 0], xs, lo2) - xy[:, 1]; sp = near & (L == 0) & ins_ext & (below > 0) & (below < 0.6); L[w | sp] = 2; L[sk] = 0
    spec.append({"name": f"her {who} eye: lash band r6b (lower edge above the tooth stubs)", "view": q["view"], "poly": poly.round(3).tolist(), "to": 1, "from": [0, 2], "deep": 0.6})
    g = np.flatnonzero(keep)[8:-8:12]; org = E.o + xs[g, None] * E.R + (lo2[g] - 0.14)[:, None] * E.U + 30 * E.N; pr, di = em.cast(org, np.repeat(-E.N[None], len(g), 0)); ok = pr >= 0
    lines[k] = (org[ok] - di[ok, None] * E.N).round(3).tolist()
    print(f"eye {k}: band height median {np.median(2 * half[keep][45:-45]):.2f} mm; black below / beside the band -> white {A[w].sum():.2f}, -> skin {A[sk].sum():.2f} mm2; skin specks under the edge -> white {A[sp].sum():.2f} mm2; line pts {int(ok.sum())}")
z["l"] = L.astype(z["l"].dtype); np.savez(sys.argv[2], **z); json.dump(spec, open(sys.argv[3], "w"), indent=1); json.dump(lines, open(sys.argv[4], "w"))

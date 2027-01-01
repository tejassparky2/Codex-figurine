"""poly_paint.py : draw a colour patch on a close-up and cut it INTO the model with a smooth edge (owner 2026-12-24, eight circles on the scarf lady's face: ragged hairline, notched lash, bare mouth corners).
  look   MESH DIR --pal JOB.yaml --at name:x,y,z:half:yaw,elev ...          -> DIR/name.jpg = paint | clay, 1000 px each with a pixel ruler (places from scripts/qa/circle_spots.py)
  paint  MESH DIR OUT.npz --pal JOB.yaml --do patches.json                    patches.json = [{"view": "name", "to": "black", "from": ["skin"], "poly": [[x, y], ...], "smooth": .08, "deep": .6}, ...] in panel pixels, in order
The outline is made smooth (gauss, mm), every triangle it crosses is split on it (pipeline.conforming_cut), and what lies inside, faces the camera side and is at most `deep` mm behind the seen surface gets the colour.
"from" = only these colours change (leave it out = all).  "fine": .12 = first cut the big triangles under the patch into pieces of that size (mm): small round shapes (the white dot of an eye, a bindi) come out round, without spikes.  Only the drawn patches change; the clay does not move.  Use it where fix_spot.py has no fold to follow or the fold itself is ragged: draw the edge 0.1 mm on the smooth side."""
import argparse, json, sys, numpy as np, cv2; from pathlib import Path; from PIL import Image; from scipy.ndimage import gaussian_filter1d; from scipy.spatial import cKDTree
R_ = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(R_), str(R_ / "scripts"), str(R_ / "scripts" / "qa")]
import npz_store, spot_fix as SF  # noqa: F401
from pipeline.conforming_cut import split
SF.PX = PX = 1000
def views(at): return {q.split(":")[0]: ([float(v) for v in q.split(":")[1].split(",")], float(q.split(":")[2]), *[float(v) for v in q.split(":")[3].split(",")]) for q in at}
def look(a):
    z, names, hx, C = SF.load(a.mesh, a.pal); out = Path(a.dir); out.mkdir(parents=True, exist_ok=True); W = json.loads((out / "views.json").read_text()) if (out / "views.json").is_file() else {}
    for n, (at, half, yaw, el) in views(a.at).items():
        im, i, p = SF.panel(C, at, half, yaw, el, hx); cl, *_ = SF.panel(C, at, half, yaw, el, hx, True); s = Image.new("RGB", (2 * PX, PX)); s.paste(SF.ruler(im, n), (0, 0)); s.paste(SF.ruler(cl, f"{2 * half:.1f} mm"), (PX, 0)); s.save(out / f"{n}.jpg", quality=93); np.savez_compressed(out / f"{n}.npz", p=p.astype(np.float32), ok=i >= 0); W[n] = [at, half, yaw, el]
    (out / "views.json").write_text(json.dumps(W))
def crumbs(V, F, L, near, small=.04):      # specks under `small` mm2 beside the drawn patches (a triangle that hides behind an edge) take the colour round them
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as CC
    e = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); k = e[:, 0] * (len(V) + 1) + e[:, 1]; o = np.argsort(k, kind="stable"); f = np.tile(np.arange(len(F)), 3)[o]; q = np.flatnonzero(k[o][1:] == k[o][:-1]); A, B = f[q], f[q + 1]; ln = np.linalg.norm(V[e[o][q][:, 0]] - V[e[o][q][:, 1]], axis=1)
    s = L[A] == L[B]; n, c = CC(coo_matrix((np.ones(s.sum()), (A[s], B[s])), shape=(len(F),) * 2), directed=False); ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2; sz = np.bincount(c, ar, n); d = cKDTree(near).query(V[F].mean(1), distance_upper_bound=.6)[0] < .6; hit = np.unique(c[d & (sz[c] < small)]); W = np.zeros((n, L.max() + 1)); m = ~s; np.add.at(W, (c[A[m]], L[B[m]]), ln[m]); np.add.at(W, (c[B[m]], L[A[m]]), ln[m]); L = L.copy(); k = np.isin(c, hit) & (W[c].sum(1) > 0); L[k] = W[c[k]].argmax(1); print(f"{len(hit)} specks taken up, {ar[k].sum():.3f} mm2"); return L
def fine(V, F, L, at, r, u, d, c, k, step, H, deep):      # only the faces under the patch: cut along a grid of lines, same conforming cut, so no open edge
    c = c - PX / 2; x0, y0 = c.min(0) * k - 2 * step; x1, y1 = c.max(0) * k + 2 * step; G = V[F].mean(1) - at; x, y, h = G @ r, -(G @ u), G @ d; pad = 1.5; m = np.flatnonzero((x > x0 - pad) & (x < x1 + pad) & (y > y0 - pad) & (y < y1 + pad)); top = H[np.clip(y[m] / k + PX / 2, 0, PX - 1).astype(int), np.clip(x[m] / k + PX / 2, 0, PX - 1).astype(int)]; m = m[np.abs(h[m] - top) < deep + .5]
    vi, g = np.unique(F[m], return_inverse=True); v, g, l = V[vi], g.reshape(-1, 3), L[m]; e = np.sort(np.r_[g[:, [0, 1]], g[:, [1, 2]], g[:, [2, 0]]], 1); e, n = np.unique(e, axis=0, return_counts=True); rim = np.zeros(len(v), bool); rim[e[n == 1]] = True; n0 = len(v)
    for ax, a0, a1, s in ((r, x0, x1, 1), (u, y0, y1, -1)):
        for t in np.arange(a0 + step / 2, a1, step):
            q = (v - at) @ ax * s - t; X, Y = (v - at) @ r, -((v - at) @ u); q = np.where((X > x0) & (X < x1) & (Y > y0) & (Y < y1), q, np.nan); q[:n0][rim] = np.nan; v, g, (l,), *_ = split(v, g, q, [l])
    assert np.allclose(v[:n0], V[vi]); ix = np.r_[vi, len(V) + np.arange(len(v) - n0)]; o = np.ones(len(F), bool); o[m] = False; return np.r_[V, v[n0:]], np.r_[F[o], ix[g]], np.r_[L[o], l]
def paint(a):
    z, names, hx, _ = SF.load(a.mesh, a.pal); names = list(names); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(int); near = []; D = Path(a.dir); W = json.loads((D / "views.json").read_text())
    for q in json.loads(Path(a.do).read_text()):
        at, half, yaw, el = W[q["view"]]; d, r, u = SF.ray(yaw, el); u = u if u[2] >= 0 else -u; k = 2 * half / PX; P = np.array(q["poly"], float); P = np.r_[P, P[:1]]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.arange(0, l[-1], .5); c = np.stack([np.interp(t, l, P[:, j]) for j in (0, 1)], 1); c = gaussian_filter1d(c, q.get("smooth", .08) / k / .5, axis=0, mode="wrap").astype(np.float32)
        g = np.load(D / f"{q['view']}.npz"); ok = g["ok"]; at = np.asarray(at, float)
        if q.get("fine"): V, F, L = fine(V, F, L, at, r, u, d, c, k, q["fine"], np.where(ok, (g["p"] - at) @ d, np.nan), q.get("deep", .6))
        X = (V - at); x, y, h = X @ r / k + PX / 2, PX / 2 - X @ u / k, X @ d; pad = 1.2 / k; x0, y0 = c.min(0) - pad; x1, y1 = c.max(0) + pad; m = (x > max(x0, 1)) & (x < min(x1, PX - 2)) & (y > max(y0, 1)) & (y < min(y1, PX - 2)); H = np.where(ok, (g["p"] - np.asarray(at)) @ d, np.nan)
        m = np.flatnonzero(m); top = H[y[m].astype(int), x[m].astype(int)]; m = m[np.abs(h[m] - top) < q.get("deep", .6)]; s = np.full(len(V), np.nan); s[m] = [cv2.pointPolygonTest(c, (float(a_), float(b_)), True) * k for a_, b_ in zip(x[m], y[m])]
        V, F, (L,), *_ = split(V, F, s, [L]); G = V[F].mean(1); X = G - at; x, y, h = X @ r / k + PX / 2, PX / 2 - X @ u / k, X @ d; n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ar = np.linalg.norm(n, axis=1); m = np.flatnonzero((x > max(x0, 1)) & (x < min(x1, PX - 2)) & (y > max(y0, 1)) & (y < min(y1, PX - 2)) & (n @ d > -.05 * ar)); top = H[y[m].astype(int), x[m].astype(int)]
        m = m[np.abs(h[m] - top) < q.get("deep", .6)]; m = m[[cv2.pointPolygonTest(c, (float(a_), float(b_)), False) > 0 for a_, b_ in zip(x[m], y[m])]]
        if "from" in q: m = m[np.isin(L[m], [names.index(w) for w in q["from"]])]
        w = names.index(q["to"]); print(f"{q['view']:8s} -> {q['to']:6s} {ar[m][L[m] != w].sum() / 2:.3f} mm2 changed"); near.append(G[m]); L[m] = w
    L = crumbs(V, F, L, np.vstack(near)) if near else L; from scipy.spatial import cKDTree; keep = {"protect": z["protect"][cKDTree(z["v"][z["f"]].mean(1)).query(V[F].mean(1), workers=-1)[1]]} if "protect" in z else {}; np.savez(a.out, v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(z["l"].dtype), **keep); print("faces", len(z["f"]), "->", len(F))
if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = ap.add_subparsers(dest="c", required=True); p = sp.add_parser("look"); p.add_argument("mesh"); p.add_argument("dir"); p.add_argument("--pal", required=True); p.add_argument("--at", action="append", default=[]); p = sp.add_parser("paint"); [p.add_argument(x) for x in ("mesh", "dir", "out")]; p.add_argument("--pal", required=True); p.add_argument("--do", required=True); a = ap.parse_args(); dict(look=look, paint=paint)[a.c](a)

"""retouch.py : repaint one small area along an outline traced on the clay, seen from one view.  Shape unchanged, mesh cut along the outline (stays closed).
  look : retouch.py look MODEL.npz OUT.jpg --pal "#..,#.." --view name=x,y,z,yaw,elev,half ...      clay | paint with a mm grid (0,0 = the view centre)
  apply: retouch.py apply IN.npz OUT.npz spec.json
spec = [{"name":"brow","view":[x,y,z,yaw,elev],"poly":[[u,v],...],"to":1,"from":[0],"deep":.6,"ring":.8,"ring_from":[1],"ring_to":0,"ring_pts":[first,last],"only_box":[u0,u1,v0,v1]}]
poly = outline in grid mm.  Inside: colours in `from` -> `to`.  With `ring`: within that many mm OUTSIDE the outline, `ring_from` -> `ring_to` (one clean edge all round: a whole eyebrow in one go); ring_pts = only beside these outline points.
deep = only faces within this many mm behind the front surface.  `open` is not needed: draw the outline through already correct paint where the edge must stay as it is, and use only_box to limit the work."""
import argparse, json, sys
from pathlib import Path
import numpy as np, cv2
ROOT = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts"), str(ROOT / "scripts/auto"), str(ROOT / "projects/saint_serpent_throne/color_v3/work/tools"), str(ROOT / "projects/saint_serpent_throne/color_v3/work")]


def look(a):
    import rv
    z = np.load(a.model); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(int); px = a.px; H = a.pal.split(","); g = rv.Look(V, F, np.zeros(len(F), int), ["#C8C8C8"]); p = rv.Look(V, F, L, H); rows = []
    for w in a.view:
        n, q = w.split("="); x, y, zz, yaw, el, hw = map(float, q.split(",")); o = []
        for k in (g, p):
            im = np.ascontiguousarray(np.asarray(k.shot(np.array([x, y, zz]), hw, yaw, el, px, mode="lit")[0])[..., :3]).copy(); st = 1 if hw > 3 else .5
            for t in np.arange(-np.floor(hw / st) * st, hw, st):
                c = (0, 110, 0) if abs(t - round(t)) < 1e-6 else (120, 170, 120); i = int((t + hw) / (2 * hw) * px); j = int((hw - t) / (2 * hw) * px); cv2.line(im, (i, 0), (i, px), c, 1); cv2.line(im, (0, j), (px, j), c, 1)
                if abs(t - round(t)) < 1e-6: cv2.putText(im, f"{t:.0f}", (i + 2, 12), 0, .45, (200, 0, 0), 1); cv2.putText(im, f"{t:.0f}", (2, j - 2), 0, .45, (200, 0, 0), 1)
            cv2.putText(im, n, (px // 2, px - 8), 0, .6, (0, 0, 200), 2); o.append(im)
        rows.append(np.hstack(o))
    if len(rows) > 1: rows += [np.full_like(rows[0], 255)] * (len(rows) % 2); rows = [np.hstack(rows[i:i + 2]) for i in range(0, len(rows), 2)]
    cv2.imwrite(a.out, np.vstack(rows)[..., ::-1])


def apply(a):
    from qa_az import render as RD; from pipeline.conforming_cut import split; from scipy import ndimage as ndi
    z = np.load(a.model); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16).copy(); n0 = len(F); ex = [k for k in z.files if k not in "vfl" and z[k].shape[:1] == (n0,)]; E = [z[k] for k in ex]; ppm = 50
    for q in json.load(open(a.spec)):
        P = np.array(q["poly"], float); hw = np.abs(P).max() + q.get("ring", 0) + 1; c = np.array(q["view"][:3], float); yaw, el = q["view"][3:5]; ids, f_ = RD.ortho(RD.EmbreeIds(V, F), None, RD.view_dir(yaw, el), c, hw, hw, ppm); ok = ids >= 0; i0 = np.clip(ids, 0, None)
        d = np.where(ok, (V[F[i0]].mean(2) - c) @ f_["d"], 99); d = ndi.median_filter(d, 5); m = np.zeros(ids.shape, "u1"); cv2.fillPoly(m, [np.c_[(P[:, 0] + hw) * ppm, (hw - P[:, 1]) * ppm].round().astype(np.int32)], 1); m = m > 0
        s = ndi.gaussian_filter((ndi.distance_transform_edt(m) - ndi.distance_transform_edt(~m)) / ppm, .08 * ppm); dp = q.get("deep", .6); bx = q.get("only_box")
        def fld(X):
            xy = RD.project(f_, X); v = ndi.map_coordinates(s, [xy[:, 1], xy[:, 0]], order=1, cval=-9); bad = (X - c) @ f_["d"] > ndi.map_coordinates(d, [xy[:, 1], xy[:, 0]], order=0, cval=-99) + dp
            if bx: u, w = xy[:, 0] / ppm - hw, hw - xy[:, 1] / ppm; bad |= (u < bx[0]) | (u > bx[1]) | (w < bx[2]) | (w > bx[3])
            v[bad] = np.nan; return v
        near = lambda X: (np.linalg.norm((X - c) - ((X - c) @ f_["d"])[:, None] * f_["d"], axis=1) < hw * 1.5); sv = np.full(len(V), np.nan); m = near(V); t = fld(V[m]); t[np.abs(t) > .4] = np.nan; sv[m] = t; V, F, A, *_ = split(V, F, sv, [L] + E); L = A[0].copy(); E = list(A[1:])
        C = V[F].mean(1); i = np.flatnonzero(near(C)); t = fld(C[i]); ar = np.linalg.norm(np.cross(V[F[i, 1]] - V[F[i, 0]], V[F[i, 2]] - V[F[i, 0]]), axis=1) / 2; w = (t > 0) & np.isin(L[i], q.get("from", [0])); r = np.zeros(len(i), bool)
        if "ring" in q: r = (t < 0) & (t > -q["ring"]) & np.isin(L[i], q.get("ring_from", [q["to"]]))
        if "ring_pts" in q and r.any():
            from scipy.spatial import cKDTree
            Q = np.vstack([P, P[:1]]); h = np.linspace(0, len(P), len(P) * 40, endpoint=False); k = h.astype(int); D = Q[k] + (Q[k + 1] - Q[k]) * (h - k)[:, None]; j = np.flatnonzero(r); xy = RD.project(f_, C[i[j]]); b = h[cKDTree(D).query(np.c_[xy[:, 0] / ppm - hw, hw - xy[:, 1] / ppm])[1]]; r[j[(b < q["ring_pts"][0]) | (b > q["ring_pts"][1])]] = False
        L[i[w]] = q["to"]; L[i[r]] = q.get("ring_to", 0); print(f"{q.get('name', '')}: {ar[w].sum():.2f} mm2 -> {q['to']}, outside {ar[r].sum():.2f} mm2 -> {q.get('ring_to', 0)}")
    np.savez(a.out, v=V, f=F.astype(np.int32), l=L, **dict(zip(ex, E))); e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); print("faces", n0, "->", len(F), "edges not shared by 2:", int((np.unique(e[:, 0] * len(V) + e[:, 1], return_counts=True)[1] != 2).sum()))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = ap.add_subparsers(dest="c", required=True); g = sp.add_parser("look"); g.add_argument("model"); g.add_argument("out"); g.add_argument("--pal", required=True); g.add_argument("--view", action="append", required=True); g.add_argument("--px", type=int, default=800)
    g = sp.add_parser("apply"); g.add_argument("model"); g.add_argument("out"); g.add_argument("spec"); a = ap.parse_args(); (look if a.c == "look" else apply)(a)

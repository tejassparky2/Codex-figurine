"""Designed beard / moustache outline from a few control points (owner 2026-12-16: "All should be stable and uniform").

When the owner wants a SOLID designed beard (no skin pockets at the mouth corners, one smooth lip line, two matching
sides) the clay strands are not the target: draw the outline.  One orthographic camera, a JSON spec of regions; each
region is a closed polygon = a smooth spline through `curve` control points (the designed edge, mm in the camera
plane: u along `right`, v along `up`, from `origin`) closed by the straight `close` points (which must lie inside paint
that already has the target label).  Faces carrying label `from` whose nearest visible-surface sample of that camera
is inside a region get label `to`.  The nearest-sample rule (KD-tree on the 3D surface points of every raster pixel,
reach REACH mm) also labels grazing faces and hidden strand walls, so no seam shows from the side views.

Mirror: a region with "mirror_of": NAME takes NAME's control points lifted onto the surface, reflected in the
mid-plane (spec "mirror": {"origin", "normal"}) and projected back into the camera (this allows a turned head).
`mirror_report` gives, for every pair listed in spec "pairs", the distance between one side's designed edge and the
other side's edge mirrored the same way (how well the two sides match).

Spec:
 {"camera": {"origin": [x,y,z], "right": [..], "up": [..], "normal": [..]},      # normal points AT the camera
  "window": [u0, u1, v0, v1], "ppm": 60, "reach": 0.5,
  "mirror": {"origin": [x,y,z], "normal": [..]},                                 # optional
  "pairs": [["cheek_L", "cheek_R"]],                                            # optional, report only
  "regions": [{"name": "cheek_L", "from": 0, "to": 1, "curve": [[u,v],..], "close": [[u,v],..]},
              {"name": "cheek_R", "from": 0, "to": 1, "mirror_of": "cheek_L"}]}
usage: beard_outline.py IN.npz SPEC.json OUT.npz [--protect MASK.npy] [--sheet OUT.jpg] [--dry]
       (npz keys v, f, l; every other key is copied; no triangle is cut: use csmooth / edge_cut after when the
        triangles are coarser than ~0.1 mm)"""
import sys, json
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))


def spline(pts, n_per=24, closed=False):
    """Centripetal Catmull-Rom through the control points (passes through every point, no overshoot loops)."""
    P = np.asarray(pts, float)
    if len(P) < 3:
        return P.copy()
    if closed:
        Q = np.vstack([P[-1], P, P[0], P[1]])
    else:
        Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        t0 = 0.0; t1 = t0 + max(np.linalg.norm(p1 - p0) ** 0.5, 1e-6)
        t2 = t1 + max(np.linalg.norm(p2 - p1) ** 0.5, 1e-6); t3 = t2 + max(np.linalg.norm(p3 - p2) ** 0.5, 1e-6)
        t = np.linspace(t1, t2, n_per, endpoint=False)[:, None]
        a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
        a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
        a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
        b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
        out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    out = np.vstack(out)
    return out if closed else np.vstack([out, P[-1]])


def raster(V, F, cam, window, ppm):
    """Height map (mm toward the camera, nan = background) and face ids of the window."""
    from face_trace import _ortho_raster
    o, R, U, N = (np.asarray(cam[k], float) for k in ("origin", "right", "up", "normal"))
    u0, u1, v0, v1 = window
    cen = o + 0.5 * (u0 + u1) * R + 0.5 * (v0 + v1) * U
    hm, ids = _ortho_raster(V, F, cen, R, U, N, 0.5 * (u1 - u0), 0.5 * (v1 - v0), ppm)
    return hm, ids


def uv2px(uv, window, ppm):
    uv = np.asarray(uv, float)
    return np.stack([(uv[:, 0] - window[0]) * ppm - 0.5, (window[3] - uv[:, 1]) * ppm - 0.5], 1)


def lift(uv, hm, cam, window, ppm):
    """3D surface points under camera-plane points (nearest valid pixel)."""
    from scipy import ndimage as ndi
    o, R, U, N = (np.asarray(cam[k], float) for k in ("origin", "right", "up", "normal"))
    ok = np.isfinite(hm); _, ind = ndi.distance_transform_edt(~ok, return_indices=True)
    px = np.rint(uv2px(uv, window, ppm)).astype(int)
    j = np.clip(px[:, 0], 0, hm.shape[1] - 1); i = np.clip(px[:, 1], 0, hm.shape[0] - 1)
    h = hm[ind[0][i, j], ind[1][i, j]]
    uv = np.asarray(uv, float)
    return o + uv[:, :1] * R + uv[:, 1:2] * U + h[:, None] * N


def mirror_uv(uv, hm, cam, window, ppm, mir):
    """Camera-plane points -> surface -> reflected in the mid-plane -> camera plane."""
    o, R, U = (np.asarray(cam[k], float) for k in ("origin", "right", "up"))
    mo = np.asarray(mir["origin"], float); mn = np.asarray(mir["normal"], float); mn = mn / np.linalg.norm(mn)
    P = lift(uv, hm, cam, window, ppm)
    Pm = P - 2 * ((P - mo) @ mn)[:, None] * mn
    return np.stack([(Pm - o) @ R, (Pm - o) @ U], 1)


def resolve(spec, hm):
    """Every region with its control points (mirrors resolved) and its closed polygon (mm, camera plane)."""
    cam, window, ppm = spec["camera"], spec["window"], spec["ppm"]
    byname = {r["name"]: r for r in spec["regions"]}; out = []
    for r in spec["regions"]:
        r = dict(r)
        if "mirror_of" in r:
            s = byname[r["mirror_of"]]
            r["curve"] = mirror_uv(s["curve"], hm, cam, window, ppm, spec["mirror"]).tolist()
            r["close"] = mirror_uv(s["close"], hm, cam, window, ppm, spec["mirror"]).tolist() if s.get("close") else []
        edge = spline(r["curve"], closed=not r.get("close"))
        r["edge"] = edge
        r["poly"] = np.vstack([edge, np.asarray(r["close"], float)]) if r.get("close") else edge
        out.append(r)
    return out


def masks(regs, shape, window, ppm):
    from PIL import Image, ImageDraw
    out = []
    for r in regs:
        im = Image.new("L", (shape[1], shape[0]), 0)
        ImageDraw.Draw(im).polygon([tuple(p) for p in (uv2px(r["poly"], window, ppm) + 0.5)], fill=1)
        out.append(np.array(im, bool))
    return out


def mirror_report(spec, regs, hm):
    """Per pair: mean / max distance (mm, camera plane) between side B's edge and side A's edge mirrored."""
    from scipy.spatial import cKDTree
    cam, window, ppm = spec["camera"], spec["window"], spec["ppm"]
    byname = {r["name"]: r for r in regs}; rep = {}
    for a, b in spec.get("pairs", []):
        ea = mirror_uv(byname[a]["edge"], hm, cam, window, ppm, spec["mirror"]); eb = byname[b]["edge"]
        d1, _ = cKDTree(ea).query(eb); d2, _ = cKDTree(eb).query(ea)
        rep[f"{a}|{b}"] = {"mean_mm": round(float(np.r_[d1, d2].mean()), 3), "max_mm": round(float(max(d1.max(), d2.max())), 3)}
    return rep


def apply(V, F, L, spec, protect=None, log=print):
    """-> (new labels, info, regs, (hm, ids))."""
    from scipy.spatial import cKDTree
    cam, window, ppm = spec["camera"], spec["window"], spec["ppm"]; reach = float(spec.get("reach", 0.5))
    o, R, U, N = (np.asarray(cam[k], float) for k in ("origin", "right", "up", "normal"))
    C = V[F].mean(1); q = C - o; u = q @ R; v = q @ U
    sel = np.flatnonzero((u > window[0] - 1) & (u < window[1] + 1) & (v > window[2] - 1) & (v < window[3] + 1))
    hm, ids = raster(V, F[sel], cam, window, ppm); ok = ids >= 0
    regs = resolve(spec, hm); ms = masks(regs, hm.shape, window, ppm)
    ii, jj = np.nonzero(ok)
    S = o + ((jj + 0.5) / ppm + window[0])[:, None] * R + (window[3] - (ii + 0.5) / ppm)[:, None] * U + hm[ii, jj][:, None] * N
    tree = cKDTree(S)
    A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
    L = np.asarray(L).copy(); L0 = L.copy(); info = {"regions": {}}
    prot = np.zeros(len(F), bool) if protect is None else np.asarray(protect, bool)
    for r, m in zip(regs, ms):
        cand = sel[(L0[sel] == r["from"]) & ~prot[sel]]
        # only faces whose projection is near the region (cheap prefilter)
        e = r["poly"]; cand = cand[(u[cand] > e[:, 0].min() - reach) & (u[cand] < e[:, 0].max() + reach) &
                                   (v[cand] > e[:, 1].min() - reach) & (v[cand] < e[:, 1].max() + reach)]
        d, k = tree.query(C[cand], distance_upper_bound=reach, workers=-1)
        hit = np.isfinite(d); inside = np.zeros(len(cand), bool); inside[hit] = m[ii[k[hit]], jj[k[hit]]]
        ch = cand[inside]; L[ch] = r["to"]
        info["regions"][r["name"]] = {"faces": int(len(ch)), "mm2": round(float(A[ch].sum()), 3),
                                      "design_px_mm2": round(float((m & ok).sum() / ppm ** 2), 3)}
        log(f"  {r['name']}: {len(ch)} faces, {A[ch].sum():.3f} mm2 {r['from']} -> {r['to']}")
    if spec.get("mirror") and spec.get("pairs"):
        info["mirror"] = mirror_report(spec, regs, hm)
    info["changed_mm2"] = round(float(A[L != L0].sum()), 3)
    return L, info, regs, (hm, ids, sel)


def sheet(V, F, L_before, L_after, spec, regs, ras, path, palette=None, zoom=1):
    """before | after | lit clay with the designed edges (yellow) and control points (red), same raster."""
    from scipy import ndimage as ndi
    from PIL import Image, ImageDraw
    hm, ids, sel = ras; ok = ids >= 0; window, ppm = spec["window"], spec["ppm"]
    pal = np.array(palette or [(230, 186, 168), (25, 25, 25), (250, 250, 250), (141, 73, 49), (133, 76, 131), (214, 120, 66),
                               (239, 193, 58), (187, 29, 17)], np.uint8)
    fid = sel[np.maximum(ids, 0)]
    def lab_img(L):
        im = np.full(hm.shape + (3,), 205, np.uint8); im[ok] = pal[np.clip(L[fid][ok], 0, len(pal) - 1)]; return im
    _, ind = ndi.distance_transform_edt(~ok, return_indices=True); hf = np.where(ok, hm, hm[ind[0], ind[1]])
    gy, gx = np.gradient(ndi.gaussian_filter(hf, 0.03 * ppm)); n = np.stack([-gx * ppm, gy * ppm, np.ones_like(gx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True); sh = np.clip(n @ np.array([-0.35, 0.45, 0.82]), 0, 1)
    clay = np.stack([(60 + 180 * sh).astype(np.uint8)] * 3, -1)
    tiles = []
    for nm, a, draw in (("before", lab_img(L_before), False), ("after", lab_img(L_after), False), ("design on clay", clay, True),
                        ("design on before", lab_img(L_before), True)):
        im = Image.fromarray(a)
        if zoom != 1: im = im.resize((im.width * zoom, im.height * zoom), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        if draw:
            for r in regs:
                e = (uv2px(r["edge"], window, ppm) + 0.5) * zoom
                d.line([tuple(p) for p in e], fill=(255, 220, 0), width=max(2, zoom))
                for p in (uv2px(np.asarray(r["curve"], float), window, ppm) + 0.5) * zoom:
                    d.ellipse((p[0] - 3, p[1] - 3, p[0] + 3, p[1] + 3), outline=(255, 0, 0))
        d.rectangle((0, 0, 8 + 7 * len(nm), 16), fill=(255, 255, 255)); d.text((4, 3), nm, fill=(200, 0, 0))
        tiles.append(im)
    w, h = tiles[0].size; out = Image.new("RGB", (2 * w, 2 * h))
    for i, t in enumerate(tiles): out.paste(t, ((i % 2) * w, (i // 2) * h))
    out.save(path, quality=92)


def main():
    a = sys.argv[1:]
    if len(a) < 3 or a[0] in ("-h", "--help"):
        print(__doc__); return
    prot = None
    if "--protect" in a:
        i = a.index("--protect"); prot = np.load(a[i + 1]).astype(bool); a = a[:i] + a[i + 2:]
    sh = None
    if "--sheet" in a:
        i = a.index("--sheet"); sh = a[i + 1]; a = a[:i] + a[i + 2:]
    dry = "--dry" in a; a = [x for x in a if x != "--dry"]
    z = dict(np.load(a[0])); spec = json.load(open(a[1]))
    V = z["v"].astype(float); F = z["f"].astype(np.int64); L0 = z["l"].astype(np.int64)
    L, info, regs, ras = apply(V, F, L0, spec, prot)
    if sh: sheet(V, F, L0, L, spec, regs, ras, sh, zoom=int(spec.get("sheet_zoom", 1)))
    if not dry:
        z["l"] = L.astype(z["l"].dtype); np.savez(a[2], **z)
    json.dump(info, open(a[2] + ".json", "w"), indent=1); print(json.dumps(info))


if __name__ == "__main__":
    main()

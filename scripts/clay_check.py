"""clay_check: does the PAINT follow the CLAY, on the whole model, from every side? (magenta = wrong)

Owner 2026-12-14 (couple li hero, circles on collar gold, hairline, brows, eyes): "So many uncolored edges so many
colors leaks even on dress ... our auto detector not catching?". Ported idea: the Codex team's relief audit
(`codex 3d model color/surface_color/relief_audit.py` + `relief.py ridge()`, 2026-12-14): edges are re-derived from the
raw clay depth with NO palette as input, then compared with the paint; magenta overlay; the build is HELD (exit 2)
while findings remain. Theirs needs per-face landmarks; this one needs none, so it runs on any job, whole body.

Per view (yaw, elev) the silhouette is tiled at --ppm px/mm (near-orthographic face-id renders, one GPU context):
  height H from the hit points; steep / grazing pixels (slope > --max-slope) and occluding contours are not judged.
  1 RAISED FEATURES  relief = H - grey_opening(H, disc --open mm) > --t-up: brow pads, beads, buttons, lash ridges,
    raised borders, nose ring. A raised blob whose dominant colour differs from its surroundings is a coloured feature:
      uncoloured = inside the blob (eroded --tol) but not its colour   (skin strips on brows, white slivers in beads)
      spill      = its colour on FLAT clay within --ring mm outside the blob   (gold round beads, black round brows)
  2 OFF-CREASE EDGES  colour boundaries that run beside a sculpted crease (valley: Laplacian of the smoothed height >
    --k-crease) at --tol < distance <= --reach instead of on it: hairlines, collar / cuff seams, garment borders.
  3 RELIEF-ONLY COLOURS  --relief-labels 3,..: that colour should sit on raised clay (gold jewellery); a flat patch
    of it (> --min-area, < --flat-max mm2, more than --ring from raised clay of it) is a finding (gold on a white
    collar). Bigger flat pieces are designed flat parts (stole border, shoes) and are not flagged.
Findings = connected flagged pixels >= --min-area mm2 (or crease runs >= --min-len mm), merged across views by 3D
position (0.6 mm). --circles owner circles [{"name","at":[x,y,z],"radius"}] -> flagged mm2 inside each (fixtures:
the start mesh must FLAG them, the fixed mesh must PASS). --declared same format: findings inside are not counted.

usage: clay_check.py model.npz OUT_DIR [--palette "#hex,..."] [--views "0,0;45,0;-45,0;90,0;-90,0;180,0;0,35;0,-35"]
       [--ppm 40] [--tile 20] [--relief-labels 3] [--circles c.json] [--declared d.json] [--box x0,x1,y0,y1,z0,z1]
model.npz: v, f, l (per-face label) or V, F, L. Output: OUT/clay_check.json, OUT/view_<yaw>_<elev>.jpg (paint, magenta
= finding, orange = off-crease edge). Exit 0 PASS, 2 HOLD. yaw/elev as color_r1/rv.py (yaw 0 looks along +y).
"""
import argparse, json, math, sys, time
from pathlib import Path
import numpy as np
import cv2
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline.camera import Camera
from pipeline.render import Renderer
from pipeline import model as M

HEX = ["#E6BAA8", "#141416", "#F4F4F4", "#D4AF37", "#00B51B", "#BB1D11", "#01387B", "#F9A800", "#B9B9B9", "#854C83"]


def load(path):
    z = np.load(path)
    k = {x.lower(): x for x in z.files}
    return (z[k["v"]].astype(np.float64), z[k["f"]].astype(np.int64), z[k["l"]].astype(np.int64))


def view_dir(yaw, elev):
    a, e = math.radians(yaw), math.radians(elev)
    d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e)])
    s = np.cross(d, [0, 0, 1.0]); s /= np.linalg.norm(s)
    return d, s, np.cross(s, d)


def ortho_cam(c, d, s, u, half, W, fov_deg=3.0):
    fov = math.radians(fov_deg); dist = half / math.tan(fov / 2)
    eye = c - d * dist
    return Camera(eye.tolist(), d.tolist(), s.tolist(), u.tolist(), fov, W, W, near=dist * 0.5, far=dist * 1.5 + 400)


def disc(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def hits(V, F, ids, cam):
    ok = ids >= 0
    yy, xx = np.nonzero(ok)
    rays = cam.rays(np.stack([xx, yy], 1))
    T = V[F[ids[ok]]]
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    den = (rays * n).sum(1); den = np.where(np.abs(den) < 1e-9, 1e-9, den)
    t = ((T[:, 0] - np.asarray(cam.eye)) * n).sum(1) / den
    P = np.full(ids.shape + (3,), np.nan); P[ok] = np.asarray(cam.eye) + rays * t[:, None]
    nd = np.abs((n * np.asarray(cam.f)).sum(1))
    cosv = np.zeros(ids.shape); cosv[ok] = nd
    return P, cosv


def contours(ids, F):
    """occluding contours: neighbouring pixels whose faces share no vertex, or object next to background."""
    jump = np.zeros(ids.shape, bool)
    for ax in (0, 1):
        a = ids[:-1] if ax == 0 else ids[:, :-1]; b = ids[1:] if ax == 0 else ids[:, 1:]
        j = (a < 0) ^ (b < 0)
        m = (a >= 0) & (b >= 0) & (a != b)
        share = (F[a[m]][:, :, None] == F[b[m]][:, None, :]).any((1, 2))
        jj = np.zeros(a.shape, bool); jj[m] = ~share; j |= jj
        if ax == 0: jump[:-1] |= j; jump[1:] |= j
        else: jump[:, :-1] |= j; jump[:, 1:] |= j
    return jump


def analyse(ids, P, cosv, F, L, d, a):
    """one tile -> dict of masks (uncoloured, spill, offcrease, flatrelief) and the label image."""
    ppm = a.ppm
    ok = ids >= 0
    lab = np.where(ok, L[np.clip(ids, 0, None)], -1)
    H = np.where(ok, -(np.nan_to_num(P) @ d), np.nan)
    # fill the background with the nearest height so morphology does not see a cliff at the silhouette
    if ok.any():
        idx = ndi.distance_transform_edt(~ok, return_distances=False, return_indices=True)
        Hf = H[idx[0], idx[1]].astype(np.float32)
    else:
        Hf = np.zeros(ids.shape, np.float32)
    sil = ndi.binary_dilation(contours(ids, F), iterations=max(1, int(round(0.08 * ppm))))
    judged = ok & ~sil & (cosv >= math.cos(math.radians(a.max_slope)))
    Hs = cv2.GaussianBlur(Hf, (0, 0), max(0.5, 0.03 * ppm))
    base = cv2.morphologyEx(Hs, cv2.MORPH_OPEN, disc(max(1, int(round(a.open * ppm)))))
    rel = Hs - base
    raised = ok & ~sil & (rel > a.t_up)      # blobs never join across an occluding contour (frame over a nose)
    tol = max(1, int(round(a.tol * ppm))); ring = max(tol + 1, int(round(a.ring * ppm)))
    out = {k: np.zeros(ids.shape, bool) for k in ("uncoloured", "spill", "offcrease", "flatrelief")}
    comp, n = ndi.label(raised, structure=np.ones((3, 3)))
    nl = int(L.max()) + 2
    if n:
        cnt = np.bincount(comp.ravel(), minlength=n + 1)
        keep = cnt >= a.min_blob * ppm * ppm; keep[0] = False
        comp = np.where(keep[comp], comp, 0)
        # dominant colour per blob
        m = comp > 0
        hist = np.bincount(comp[m] * nl + (lab[m] + 1), minlength=(n + 1) * nl).reshape(n + 1, nl)
        dom = hist.argmax(1) - 1; frac = hist.max(1) / np.maximum(hist.sum(1), 1)
        # nearest blob for every pixel, distance in px
        dist, (iy, ix) = ndi.distance_transform_edt(comp == 0, return_indices=True)
        near = comp[iy, ix]
        flat = ok & ~raised
        ringm = flat & (dist > tol) & (dist <= ring)
        rh = np.bincount(near[ringm] * nl + (lab[ringm] + 1), minlength=(n + 1) * nl).reshape(n + 1, nl)
        rdom = rh.argmax(1) - 1
        feat = (dom != rdom) & (frac >= 0.6) & (rh.sum(1) > 0) & keep
        inner = ndi.binary_erosion(comp > 0, disc(tol)) & (comp > 0)
        out["uncoloured"] = judged & inner & feat[comp] & (lab != dom[comp])
        out["spill"] = judged & ringm & feat[near] & (lab == dom[near])
    # relief-only colours (e.g. gold): on flat clay farther than --ring from any raised clay of that colour
    for rl in a.relief_labels:
        rr = raised & (lab == rl)
        dr = ndi.distance_transform_edt(~rr) if rr.any() else np.full(ids.shape, 1e9)
        fl = ok & (lab == rl) & ~raised & (dr > ring)
        # a big flat piece of that colour is a DESIGNED flat part (stole border, shoe), not a patch: keep only pieces
        # smaller than --flat-max mm2 in this view (collar patches 1-10 mm2; borders are long strips far bigger)
        pc, pn = ndi.label(fl, structure=np.ones((3, 3)))
        if pn:
            sz = np.bincount(pc.ravel(), minlength=pn + 1) / ppm ** 2
            small = sz < a.flat_max; small[0] = False
            fl &= small[pc]
        out["flatrelief"] |= judged & fl
    # off-crease colour edges
    lap = cv2.Laplacian(cv2.GaussianBlur(Hf, (0, 0), max(0.7, 0.06 * ppm)), cv2.CV_32F) * ppm
    crease = ok & (lap > a.k_crease)
    b = np.zeros(ids.shape, bool)
    b[:-1] |= (lab[:-1] != lab[1:]) & ok[:-1] & ok[1:]; b[:, :-1] |= (lab[:, :-1] != lab[:, 1:]) & ok[:, :-1] & ok[:, 1:]
    dc = ndi.distance_transform_edt(~crease) if crease.any() else np.full(ids.shape, 1e9)
    out["offcrease"] = judged & b & (dc > tol) & (dc <= a.reach * ppm) & ~raised
    return out, lab, rel


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model"); ap.add_argument("out")
    ap.add_argument("--palette", default=",".join(HEX))
    ap.add_argument("--views", default="0,0;45,0;-45,0;90,0;-90,0;135,0;-135,0;180,0;0,35;0,-35")
    ap.add_argument("--ppm", type=float, default=40); ap.add_argument("--tile", type=float, default=20)
    ap.add_argument("--open", type=float, default=0.7, help="mm: features narrower than 2x this count as raised")
    ap.add_argument("--t-up", type=float, default=0.06); ap.add_argument("--tol", type=float, default=0.06)
    ap.add_argument("--ring", type=float, default=0.3); ap.add_argument("--reach", type=float, default=0.42)
    ap.add_argument("--k-crease", type=float, default=1.2, help="Laplacian (1/mm) of a valley that counts as a crease")
    ap.add_argument("--max-slope", type=float, default=60.0); ap.add_argument("--min-blob", type=float, default=0.02)
    ap.add_argument("--min-area", type=float, default=0.03); ap.add_argument("--min-len", type=float, default=0.8)
    ap.add_argument("--relief-labels", default="", help="labels that may only sit on raised clay, e.g. 3 (gold)")
    ap.add_argument("--flat-max", type=float, default=15.0,
                    help="mm2: flat pieces of a relief-only colour bigger than this are designed (borders, shoes)")
    ap.add_argument("--circles"); ap.add_argument("--declared"); ap.add_argument("--box")
    ap.add_argument("--no-crease-gate", action="store_true", help="report off-crease edges but do not HOLD on them")
    a = ap.parse_args()
    a.relief_labels = [int(x) for x in a.relief_labels.split(",") if x.strip()]
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    V, F, L = load(a.model)
    hexes = [h.strip() for h in a.palette.split(",")]
    hexes += HEX[len(hexes):] if len(hexes) < int(L.max()) + 1 else []
    sel = np.ones(len(V), bool)
    if a.box:
        b = [float(x) for x in a.box.split(",")]
        sel = (V[:, 0] >= b[0]) & (V[:, 0] <= b[1]) & (V[:, 1] >= b[2]) & (V[:, 1] <= b[3]) & (V[:, 2] >= b[4]) & (V[:, 2] <= b[5])
    fsel = sel[F].all(1)
    Fd = F[fsel]; fmap = np.flatnonzero(fsel)
    model = M.Model(V.astype(np.float32), Fd.astype(np.int32), L[fsel].astype(np.int16), hexes)
    R = Renderer(model, hexes)
    ppm, tile = a.ppm, a.tile
    W = int(round(tile * ppm))
    finds = []; sheets = []
    pal = np.array([M.hex_rgb(h) for h in hexes], np.uint8)
    t0 = time.time()
    circ = json.loads(Path(a.circles).read_text()) if a.circles else []
    decl = json.loads(Path(a.declared).read_text()) if a.declared else []
    for c in circ: c["flag_mm2"] = 0.0; c["seen"] = False
    for vs in a.views.split(";"):
        yaw, elev = (float(x) for x in vs.split(","))
        d, s, u = view_dir(yaw, elev)
        Vs = V[sel]
        us, uu = Vs @ s, Vs @ u
        x0, x1, z0, z1 = us.min(), us.max(), uu.min(), uu.max()
        nx, nz = int(math.ceil((x1 - x0) / tile)), int(math.ceil((z1 - z0) / tile))
        cen_d = float((Vs @ d).mean())
        mosaic = np.full((nz * W, nx * W, 3), 238, np.uint8)
        for iz in range(nz):
            for ix in range(nx):
                cx, cz = x0 + (ix + 0.5) * tile, z1 - (iz + 0.5) * tile
                inside = ((us > cx - tile / 2) & (us < cx + tile / 2) & (uu > cz - tile / 2) & (uu < cz + tile / 2)).any()
                if not inside: continue
                c = s * cx + u * cz + d * cen_d
                cam = ortho_cam(c, d, s, u, tile / 2, W)
                with R.ctx:
                    ids0 = np.asarray(R.ids(cam))
                    img = R.colour(cam, lit=True, ss=1)
                ids = np.where(ids0 >= 0, fmap[np.clip(ids0, 0, None)], -1)
                if not (ids >= 0).any(): continue
                P, cosv = hits(V, F, ids, cam)
                m, lab, rel = analyse(ids, P, cosv, F, L, d, a)
                ov = img.copy()
                for key, col in (("offcrease", (255, 140, 0)), ("uncoloured", (255, 0, 177)), ("spill", (255, 0, 177)),
                                 ("flatrelief", (255, 0, 177))):
                    ov[m[key]] = col
                mosaic[iz * W:(iz + 1) * W, ix * W:(ix + 1) * W] = ov
                areas = {k: v for k, v in m.items() if k != "offcrease"}
                for kind, mk in list(areas.items()) + [("offcrease", m["offcrease"])]:
                    g = ndi.binary_dilation(mk, iterations=2) if kind == "offcrease" else mk
                    cl, cn = ndi.label(g, structure=np.ones((3, 3)))
                    if not cn: continue
                    cnt = np.bincount(cl.ravel(), minlength=cn + 1)
                    for k in range(1, cn + 1):
                        pix = (cl == k) & mk
                        if kind == "offcrease":
                            size = pix.sum() / ppm
                            if size < a.min_len: continue
                        else:
                            size = cnt[k] / ppm ** 2
                            if size < a.min_area: continue
                        Pk = P[pix]; Pk = Pk[np.isfinite(Pk[:, 0])]
                        if not len(Pk): continue
                        xyz = np.median(Pk, 0)
                        finds.append(dict(kind=kind, view=[yaw, elev], at=[round(float(x), 2) for x in xyz],
                                          size=round(float(size), 4), unit="mm" if kind == "offcrease" else "mm2"))
                # circles (fixtures)
                for cc in circ:
                    q = cam.project(np.array(cc["at"], float))[0]
                    px, py = int(round(q[0])), int(round(q[1]))
                    if not (0 <= px < W and 0 <= py < W): continue
                    Pv = P[max(0, py - 2):py + 3, max(0, px - 2):px + 3].reshape(-1, 3)
                    Pv = Pv[np.isfinite(Pv[:, 0])]
                    if not len(Pv) or np.linalg.norm(Pv - np.array(cc["at"]), axis=1).min() > max(1.0, cc["radius"]):
                        continue      # hidden in this view
                    cc["seen"] = True
                    r = cc["radius"] * ppm
                    yy, xx = np.mgrid[0:W, 0:W]
                    inr = (xx - px) ** 2 + (yy - py) ** 2 <= r * r
                    f_area = ((m["uncoloured"] | m["spill"] | m["flatrelief"]) & inr).sum() / ppm ** 2
                    f_len = (m["offcrease"] & inr).sum() / ppm
                    cc["flag_mm2"] = max(cc["flag_mm2"], round(float(f_area), 4))
                    cc["offcrease_mm"] = max(cc.get("offcrease_mm", 0.0), round(float(f_len), 3))
        name = f"view_{int(yaw):+04d}_{int(elev):+03d}.jpg"
        sc = min(1.0, 2400 / max(mosaic.shape[:2]))
        cv2.imwrite(str(out / name), cv2.cvtColor(cv2.resize(mosaic, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA),
                                                   cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
        sheets.append(name)
        print(f"view {yaw:+.0f},{elev:+.0f}: {nx}x{nz} tiles, findings so far {len(finds)}, {time.time() - t0:.0f} s",
              flush=True)
    R.ctx.release()
    # merge findings across views by 3D position + kind (keep the largest)
    finds.sort(key=lambda f: -f["size"])
    merged = []
    for f in finds:
        p = np.array(f["at"])
        for g in merged:
            if g["kind"] == f["kind"] and np.linalg.norm(np.array(g["at"]) - p) < 0.6:
                g["views"].append(f["view"]); break
        else:
            f = dict(f); f["views"] = [f.pop("view")]; merged.append(f)
    for f in merged:
        f["declared"] = any(np.linalg.norm(np.array(f["at"]) - np.array(c["at"])) <= c["radius"] for c in decl)
    gating = [f for f in merged if not f["declared"] and not (a.no_crease_gate and f["kind"] == "offcrease")]
    tot = {k: round(sum(f["size"] for f in merged if f["kind"] == k), 3)
           for k in ("uncoloured", "spill", "flatrelief", "offcrease")}
    res = dict(model=str(a.model), status="HOLD" if gating else "PASS", totals=tot,
               counts={k: sum(f["kind"] == k for f in gating) for k in tot}, findings=merged[:400],
               circles=circ, sheets=sheets, params={k: v for k, v in vars(a).items() if k not in ("model", "out")},
               seconds=round(time.time() - t0, 1))
    (out / "clay_check.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(dict(status=res["status"], totals=tot, counts=res["counts"],
                          circles=[{k: c.get(k) for k in ("name", "flag_mm2", "offcrease_mm", "seen")} for c in circ]),
                     indent=1))
    sys.exit(2 if gating else 0)


if __name__ == "__main__":
    main()

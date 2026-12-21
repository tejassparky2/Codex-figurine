"""v12_paint.py IN.npz OUT.npz [--dbg DIR] : scarf lady v8 face repaint with SMOOTH cut edges (owner 2026-12-21 on v8a: "So worst leaks every
where in face so many uncolored edges please first see how we colored previous models then do correct").
Why v8a was ragged: every feature was set face by face (majority / threshold per triangle) and then patched face by face again by the
bare-edge fills; each pass added saw teeth.  Here every feature is ONE smooth 2D shape in a view, cut INTO the triangles along its
signed-distance field (scripts/face_trace.cut_split, as v4c_cut did for the irises), then the faces of the zone take the shape's label
by centroid.  No face-by-face fill afterwards.
  brows  : the WHOLE sculpted pad (FACE_LESSONS B1): relief (depth - 0.7 mm blur) > T flood from the pad centre in a view along the
           pad normal (v5_brows numbers), holes filled, closed 0.15 / opened 0.12 mm, field blurred 0.08 mm; + her right brow inner half
           from the owner's front view (add only, v5 'Rin').
  hair   : front view (yaw 0), black of the input cleaned: closed / opened 0.35 mm, pieces < 2.5 mm2 dropped, holes < 2.5 mm2 filled,
           field blurred 0.12 mm; zone = 1.2 mm round the cleaned edge, away from the brows / eyes.
  lashes : (after v12_clay smoothed the comb) one band above the traced opening (work/eyemask_*.npz 'op', the eyeball did not move):
           LASH mm wide (EDT from the opening's upper edge), 40 % at the inner corner growing to full over 15 % of the width (FACE_LESSONS
           L1), square ends; zone = 0.75 mm round the opening + the old lash mask; inside the opening nothing changes.
Labels 0 skin 1 black 2 white."""
import sys, argparse, json
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
import face_trace as FT
ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--dbg"); ap.add_argument("--lash", type=float, default=0.55)
ap.add_argument("--only", default="brows,hair,lash")
a = ap.parse_args(); ONLY = a.only.split(",")
z = dict(np.load(a.inp)); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
extra = {k: z[k] for k in z if k not in ("v", "f", "l")}; extra["_browf"] = np.zeros(len(F), bool); fa_keys = [k for k in extra if len(extra[k]) == len(F)]
WD = Path(a.inp).parent; DBG = Path(a.dbg) if a.dbg else None
if DBG: DBG.mkdir(parents=True, exist_ok=True)
SK, BK, WH = 0, 1, 2
def disk(mm, ppm): r = max(1, int(round(mm * ppm))); return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
def sdf(m, ppm, blur):
    s = (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / ppm
    return ndi.gaussian_filter(s, blur * ppm) if blur > 0 else s
def sample(img, x, y):
    H, Wd = img.shape; x = np.clip(x, 0, Wd - 1.001); y = np.clip(y, 0, H - 1.001); x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx, fy = x - x0, y - y0
    return img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy) + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy

class View:
    """ortho view: d (look dir), centre c, half sizes, ppm.  depth map dd (t along d from the pixel plane), ids, relief maps."""
    def __init__(s, d, c, hw, hh, ppm):
        E = RD.EmbreeIds(V, F); s.ids, fr = RD.ortho(E, None, d, c, hw, hh, ppm); s.d, s.s, s.u = fr["d"], fr["s"], fr["u"]; s.c = np.asarray(c, float); s.hw, s.hh, s.ppm = hw, hh, ppm
        ok = s.ids >= 0; f = np.clip(s.ids, 0, None); H, W = s.ids.shape; s.ok = ok
        xs = (np.arange(W) + 0.5) / ppm - hw; ys = hh - (np.arange(H) + 0.5) / ppm; s.gx, s.gy = np.meshgrid(xs, ys)
        P = s.c + s.gx[..., None] * s.s + s.gy[..., None] * s.u; T0 = V[F[f, 0]]; nf = np.cross(V[F[f, 1]] - T0, V[F[f, 2]] - T0); den = nf @ s.d
        den = np.where(np.abs(den) < 1e-12, 1e-12, den); dd = np.where(ok, ((T0 - P) * nf).sum(-1) / den, np.nan); s.dd = np.nan_to_num(dd, nan=np.nanmax(dd))
    def rel(s, blur): return -(s.dd - ndi.gaussian_filter(s.dd, blur * s.ppm))
    def proj(s, X):
        r = X - s.c; return (r @ s.s + s.hw) * s.ppm - 0.5, (s.hh - r @ s.u) * s.ppm - 0.5, r @ s.d
    def labels(s): return np.where(s.ok, L[np.clip(s.ids, 0, None)], -1)

def cut_and_label(vw, mask, zone, blur, rule, tag):
    """cut the mask edge into the triangles (vertices seen in the view inside zone), then faces seen in zone: rule(old, inside) -> new."""
    global V, F, L
    fld_img = sdf(mask, vw.ppm, blur); zf = zone.astype(float)
    x, y, t = vw.proj(V); H, W = mask.shape; inw = (x >= 0) & (x < W - 1) & (y >= 0) & (y < H - 1)
    vis = np.zeros(len(V), bool); vis[inw] = (np.abs(t[inw] - sample(vw.dd, x[inw], y[inw])) < 0.05) & (sample(zf, x[inw], y[inw]) > 0.5)
    fld = np.full(len(V), np.nan); fld[vis] = sample(fld_img, x[vis], y[vis])
    arrs = [L] + [extra[k] for k in fa_keys]; n0 = len(F)
    V, F, arrs, n = FT.cut_split(V, F, fld, arrs); L = arrs[0]; [extra.__setitem__(k, arr) for k, arr in zip(fa_keys, arrs[1:])]
    Cc = V[F].mean(1); x, y, t = vw.proj(Cc); inw = (x >= 0) & (x < W - 1) & (y >= 0) & (y < H - 1); idx = np.flatnonzero(inw)
    xi, yi = np.round(x[idx]).astype(int), np.round(y[idx]).astype(int); seen = (np.abs(t[idx] - vw.dd[yi, xi]) < 0.05) & zone[yi, xi]
    idx, xi, yi = idx[seen], xi[seen], yi[seen]; inside = sample(fld_img, x[idx], y[idx]) < 0
    new = rule(L[idx], inside); chg = new != L[idx]; L[idx] = new
    print(f"{tag}: cut {n} faces ({n0} -> {len(F)}), relabelled {int(chg.sum())} of {len(idx)} seen zone faces", flush=True)
    return idx

nF_ = lambda: (lambda n: n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12))(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]))
rep = {}
brow_masks = []
if "brows" in ONLY:
    BROWS = {"R": (np.array([-37.75, 0, 124.5]), 5.9, 2.6, 0.10), "L": (np.array([-26.2, 0, 127.9]), 5.4, 3.1, 0.14)}
    # her right brow: the upper-lid fold bulge joins the pad at its outer end (only a faint slit between them) -> nothing below the slit
    # line; the sculpted knob rising at the inner end (a spike in the owner's front view, not in the art) is cut flat.  view mm (gx, gy).
    BROW_CUT = {"R": dict(below=[(-6.7, -1.62), (-4.76, -1.54), (-2.83, -1.42), (-0.9, -1.24), (0.0, -1.12), (0.73, -0.80), (3.94, -0.55), (6.0, -0.50)], above_from=(4.6, 1.0))}
    PPM = 120
    for name, (c0, hw, hh, T) in BROWS.items():
        C = V[F].mean(1); nF = nF_()
        col = (np.abs(C[:, 0] - c0[0]) < 0.15) & (np.abs(C[:, 2] - c0[2]) < 0.15); c = C[col][np.argmin(C[col][:, 1])].copy()
        n = nF[np.linalg.norm(C - c, axis=1) < 1.5].mean(0); n /= np.linalg.norm(n)
        vw = View(-n, c, hw + 1, hh + 1, PPM); relB = vw.rel(0.7); relS = vw.rel(0.25)
        win = (np.abs(vw.gx) <= hw) & (np.abs(vw.gy) <= hh); H, W = relB.shape; cy, cx = H // 2, W // 2
        reg = (relB > T) & win & vw.ok
        if name in BROW_CUT:
            bc = BROW_CUT[name]; px_, py_ = np.array(bc["below"]).T
            ln = np.interp(vw.gx, px_, py_); reg &= ~((vw.gx <= px_[-1]) & (vw.gy < ln))
            ax, ay = bc["above_from"]; reg &= ~((vw.gx > ax) & (vw.gy > ay))
        lab, _ = ndi.label(reg)
        cand = lab[cy - 60:cy + 60, cx - 60:cx + 60]; ks, cn = np.unique(cand[cand > 0], return_counts=True); pad = lab == ks[np.argmax(cn)]
        pad = ndi.binary_fill_holes(pad)
        pad = cv2.morphologyEx(pad.astype(np.uint8), cv2.MORPH_OPEN, disk(0.15, PPM)).astype(bool)          # cut thin necks (lid fold) first
        lab, _ = ndi.label(pad); pad = lab == np.bincount(lab[lab > 0]).argmax()
        pad = pad | (cv2.dilate(pad.astype(np.uint8), disk(0.06, PPM)).astype(bool) & (relS < 0))          # the foot valley half
        pad = cv2.morphologyEx(pad.astype(np.uint8), cv2.MORPH_CLOSE, disk(0.10, PPM)).astype(bool); pad = ndi.binary_fill_holes(pad)
        old = vw.labels(); near = cv2.dilate(pad.astype(np.uint8), disk(0.55, PPM)).astype(bool)
        zone = win & near & vw.ok & np.isin(old, [SK, BK])
        def rule(o, ins): return np.where(np.isin(o, [SK, BK]), np.where(ins, BK, SK), o).astype(np.int16)
        prot = extra.get("protect");
        idx = cut_and_label(vw, pad, zone, 0.08, rule, f"brow {name}"); extra["_browf"][idx[L[idx] == BK]] = True
        rep[f"brow_{name}_mm2"] = round(pad.sum() / PPM ** 2, 2); brow_masks.append((vw, pad))
        if DBG:
            im = cv2.applyColorMap(np.clip((relB + 0.15) / 0.3 * 255, 0, 255).astype(np.uint8), cv2.COLORMAP_JET); ov = im.copy(); ov[pad] = (20, 20, 20); ov[~win] //= 2
            cv2.imwrite(str(DBG / f"v12_brow_{name}.jpg"), np.concatenate([im, ov], 1))
    # her right brow inner half seen from the owner's front (v5 Rin, add only)
    c0, hw, hh = np.array([-34.2, 0, 125.0]), 1.8, 1.4
    C = V[F].mean(1); col = (np.abs(C[:, 0] - c0[0]) < 0.15) & (np.abs(C[:, 2] - c0[2]) < 0.15); c = C[col][np.argmin(C[col][:, 1])].copy()
    vw = View(RD.view_dir(0, 0), c, hw + 1, hh + 1, 120); relB = vw.rel(0.7); win = (np.abs(vw.gx) <= hw) & (np.abs(vw.gy) <= hh)
    reg = (relB > 0.10) & win & vw.ok; lab, nl = ndi.label(reg)
    if nl:
        H, W = reg.shape; cand = lab[H // 2 - 60:H // 2 + 60, W // 2 - 60:W // 2 + 60]; ks, cn = np.unique(cand[cand > 0], return_counts=True)
        if len(ks):
            pad = ndi.binary_fill_holes(lab == ks[np.argmax(cn)]); pad = cv2.morphologyEx(pad.astype(np.uint8), cv2.MORPH_CLOSE, disk(0.15, 120)).astype(bool)
            pad = cv2.morphologyEx(pad.astype(np.uint8), cv2.MORPH_OPEN, disk(0.12, 120)).astype(bool)
            old = vw.labels(); zone = win & vw.ok & np.isin(old, [SK, BK]) & cv2.dilate(pad.astype(np.uint8), disk(0.2, 120)).astype(bool)
            idx = cut_and_label(vw, pad, zone, 0.08, lambda o, ins: np.where(ins & (o == SK), BK, o).astype(np.int16), "brow Rin (add)")
            extra["_browf"][idx[L[idx] == BK]] = True
            brow_masks.append((vw, pad))

def brow_px(vw):
    """pixels of view vw that hold a brow face (black, within the brow masks' views) -> excluded from the hair zone"""
    Cc = V[F].mean(1); m = np.zeros(vw.ids.shape, bool)
    for bv, pad in brow_masks:
        x, y, t = bv.proj(Cc); H, W = pad.shape; inw = (x >= 0) & (x < W - 1) & (y >= 0) & (y < H - 1); idx = np.flatnonzero(inw)
        xi, yi = np.round(x[idx]).astype(int), np.round(y[idx]).astype(int); ok = pad[yi, xi] & (np.abs(t[idx] - bv.dd[yi, xi]) < 0.08)
        f = np.zeros(len(F), bool); f[idx[ok]] = True; m |= f[np.clip(vw.ids, 0, None)] & vw.ok
    return m

if "hair" in ONLY:
    PPM = 50; x0, x1, z0, z1 = -48.0, -18.0, 124.0, 145.0
    vw = View(RD.view_dir(0, 0), np.array([(x0 + x1) / 2, -80.0, (z0 + z1) / 2]), (x1 - x0) / 2, (z1 - z0) / 2, PPM)
    old = vw.labels(); hair = (old == BK) & vw.ok
    bp = brow_px(vw); bp = cv2.dilate(bp.astype(np.uint8), disk(0.35, PPM)).astype(bool)
    # eyes: protect faces
    pr = extra.get("protect", np.zeros(len(F), bool)).astype(bool); ep = pr[np.clip(vw.ids, 0, None)] & vw.ok; ep = cv2.dilate(ep.astype(np.uint8), disk(0.5, PPM)).astype(bool)
    keep_out = bp | ep | (vw.gy + (z0 + z1) / 2 < 126.0)
    # the edge goes on the FOOT CREASE between forehead and hair mass (FACE_LESSONS H1/H2): watershed on -relief(1.2 mm blur),
    # markers = forehead core (relief > 0.02 joined to the forehead seed, eroded 0.3 mm) and the old hair eroded 0.8 mm
    from skimage.segmentation import watershed
    r12 = vw.rel(1.2); H_, W_ = r12.shape
    sx, sy = int((-35.0 - x0) * PPM), int((z1 - 131.0) * PPM)
    core = (r12 > 0.02) & vw.ok; labc, _ = ndi.label(core); core = labc == labc[sy, sx]
    core = cv2.erode(core.astype(np.uint8), disk(0.3, PPM)).astype(bool)
    hm = cv2.erode(hair.astype(np.uint8), disk(0.8, PPM)).astype(bool) & ~cv2.dilate(core.astype(np.uint8), disk(0.6, PPM)).astype(bool)
    mk = np.zeros((H_, W_), np.int32); mk[hm] = 1; mk[core] = 2; mk[~vw.ok] = 1
    ws = watershed(-r12, mk)
    h = (ws == 1) & vw.ok
    h = np.where(keep_out, hair, h)
    h = cv2.morphologyEx(h.astype(np.uint8), cv2.MORPH_OPEN, disk(0.15, PPM)).astype(bool)
    h = cv2.morphologyEx(h.astype(np.uint8), cv2.MORPH_CLOSE, disk(0.15, PPM)).astype(bool)
    lab, nl = ndi.label(h); sz = np.bincount(lab.ravel()); small = sz < 2.5 * PPM * PPM; small[0] = False; h[small[lab]] = False
    lab, nl = ndi.label(~h); sz = np.bincount(lab.ravel()); small = sz < 2.5 * PPM * PPM; small[0] = False; h[small[lab]] = True
    edge = cv2.dilate(h.astype(np.uint8), disk(1.2, PPM)).astype(bool) & cv2.dilate((~h).astype(np.uint8), disk(1.2, PPM)).astype(bool)
    zone = edge & vw.ok & ~keep_out & np.isin(old, [SK, BK]) & ~bp
    def rule(o, ins): return np.where(np.isin(o, [SK, BK]), np.where(ins, BK, SK), o).astype(np.int16)
    cut_and_label(vw, h, zone, 0.12, rule, "hairline")
    if DBG:
        im = np.where(vw.ok[..., None], np.where(old[..., None] == BK, 40, 200), 255).astype(np.uint8).repeat(3, 2); im[zone] = (im[zone] * 0.6 + np.array([0, 0, 255]) * 0.4).astype(np.uint8)
        cs, _ = cv2.findContours(h.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE); cv2.drawContours(im, cs, -1, (0, 200, 0), 1); cv2.imwrite(str(DBG / "v12_hair.jpg"), im)

if "lash" in ONLY:
    for name in ("R", "L"):
        m = np.load(WD / f"eyemask_{name}.npz"); ppm = float(m["ppm"]); hw = float(m["hw"]); op, oldlash = m["op"], m["lash"]
        vw = View(m["d"], m["c"], hw, hw, ppm); assert vw.ids.shape == op.shape
        ys, xs = np.nonzero(op); H, W = op.shape; top = np.full(W, -1)
        for x in np.unique(xs): top[x] = ys[xs == x].min()
        xa, xb = xs.min(), xs.max(); nose_left = (-31.5 - float(m["c"][0])) * float(m["s"][0]) < 0   # face midline (x -31.5) on the view's left?
        inner_x = xa if nose_left else xb
        # upper edge pixels -> distance field
        e = np.zeros_like(op); xx = np.unique(xs); e[top[xx], xx] = True
        dist = ndi.distance_transform_edt(~e) / ppm
        frac = np.abs(np.arange(W) - inner_x) / max(xb - xa, 1)                        # 0 at the inner corner -> 1 at the outer
        LW = {"R": 0.60, "L": 0.75}.get(name, a.lash)     # = the smoothed lid ridge's width in each eye view (old traced ridge median 0.63 / 0.785)
        wid = LW * np.clip(0.4 + 0.6 * frac / 0.15, 0.4, 1.0)
        yy = np.arange(H)[:, None]; above = np.zeros_like(op)
        for x in xx: above[:top[x] + 1, x] = True
        lash = (dist <= wid[None, :]) & above & ~op
        lash[:, :xa] = False; lash[:, xb + 1:] = False
        outer_x = xb if nose_left else xa                                                    # the sculpted outer wing (art has a small wing)
        wing = oldlash.copy(); 
        if nose_left: wing[:, :xb - int(0.15 * ppm)] = False
        else: wing[:, xa + int(0.15 * ppm):] = False
        # the lid ridge goes on past the white's outer corner (art: a small wing): the old traced ridge there, opened + blurred smooth
        wing = cv2.morphologyEx(wing.astype(np.uint8), cv2.MORPH_OPEN, disk(0.12, ppm)).astype(bool)
        wing = ndi.gaussian_filter(wing.astype(float), 0.08 * ppm) > 0.5
        lab_, n_ = ndi.label(wing | lash); keepc = np.unique(lab_[lash]); wing &= np.isin(lab_, keepc[keepc > 0])
        lash |= wing
        lash = cv2.morphologyEx(lash.astype(np.uint8), cv2.MORPH_CLOSE, disk(0.12, ppm)).astype(bool)
        lash = cv2.morphologyEx(lash.astype(np.uint8), cv2.MORPH_CLOSE, disk(0.05, ppm)).astype(bool)
        lash = ndi.gaussian_filter(lash.astype(float), 0.03 * ppm) > 0.5; lash &= ~op
        dop = ndi.distance_transform_edt(~op) / ppm
        zone = vw.ok & ~op & ((dop <= 0.75) | cv2.dilate(oldlash.astype(np.uint8), disk(0.35, ppm)).astype(bool))
        outer = np.zeros_like(op); 
        if nose_left: outer[:, xb:] = True
        else: outer[:, :xa + 1] = True
        zone |= vw.ok & ~op & outer & (dop <= 1.3)
        zone &= ~(extra["_browf"][np.clip(vw.ids, 0, None)])
        def rule(o, ins): return np.where(np.isin(o, [SK, BK, WH]), np.where(ins, BK, SK), o).astype(np.int16)
        idx = cut_and_label(vw, lash, zone, 0.03, rule, f"lash {name}")
        pr = extra["protect"].astype(bool); pr[idx] = True; extra["protect"] = pr
        lw = []
        for x in range(xa, xb + 1):
            col = np.nonzero(lash[:, x])[0]
            if len(col): lw.append(len(col) / ppm)
        rep[f"lash_{name}"] = dict(W_mm=round((xb - xa) / ppm, 2), width_p05=round(float(np.percentile(lw, 5)), 3), width_med=round(float(np.median(lw)), 3), cols_without=int((xb - xa + 1) - len(lw)))
        if DBG:
            im = np.full(op.shape + (3,), 200, np.uint8); im[op] = 255; im[lash] = 30; im[oldlash & ~lash] = (0, 0, 200); cv2.imwrite(str(DBG / f"v12_lash_{name}.jpg"), im)
print(json.dumps(rep))
extra.pop("_browf"); np.savez(a.out, v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), **extra)

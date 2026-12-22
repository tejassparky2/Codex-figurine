"""v19_design.py IN OUT : Pixar-style DESIGNED features traced by hand on the relief grids (tools/v18_grid.py --relief, dbg18/*_rel.png):
each feature = one smooth closed spline (pixel points of its grid), cut into the triangles along its signed distance (face_trace.cut_split),
then every face SEEN in that view inside the zone (shape dilated ZONE mm) takes IN if inside / OUT if outside, only when its current
label is in the allowed set.  Lash = the whole sculpted lid ridge groove-to-groove, corner to corner (owner 2026-12-21: trace the clay)."""
import sys
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi
from scipy.interpolate import splprep, splev
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
import face_trace as FT
SK, BK, WH = 0, 1, 2
FEAT = [
 # name, yaw, centre, (hw, hh), ppm, points (grid pixels), IN, OUT, allowed-in, allowed-out, zone mm, keep-out (u < umin) or None
 ("R_lash", 0, (-36.5, -36, 121.8), (4, 2), 160,
  [(160,455),(240,430),(330,400),(420,360),(490,320),(550,275),(610,237),(680,207),(750,180),(830,160),(900,150),(980,155),(1050,180),(1100,220),(1125,265),
   (1120,306),(1060,303),(1000,293),(930,277),(860,267),(790,272),(720,291),(640,316),(560,360),(480,400),(420,440),(350,470),(270,490),(200,500),(165,500)],
  BK, SK, (SK, BK, WH), (SK, BK), 0.35, None),
 ("L_lash", -30, (-24.5, -31, 125.3), (4, 2), 160,
  [(35,320),(90,275),(160,230),(240,190),(330,150),(420,115),(500,90),(560,77),(640,71),(700,77),(740,115),(800,115),(860,110),(905,123),
   (905,153),(850,170),(780,195),(700,210),(600,214),(500,216),(420,226),(340,246),(260,276),(190,311),(130,352),(95,396),(70,440),(50,470),(32,450),(28,390)],
  BK, SK, (SK, BK, WH), (SK, BK), 0.35, None),
 ("R_brow", 0, (-37.5, -37, 124.3), (6, 2), 100,
  [(150,395),(200,345),(300,287),(400,237),(500,197),(600,172),(700,160),(800,152),(900,146),(980,141),(1030,132),(1062,137),(1090,170),(1106,210),
   (1095,236),(1040,243),(950,246),(850,253),(750,271),(650,300),(550,312),(450,316),(350,335),(270,360),(200,388),(160,400)],
  BK, SK, (SK, BK), (SK, BK), 0.4, None),
 ("L_tooth", -30, (-26, -31, 114), (3, 2), 160,
  [(505,160),(498,100),(518,40),(558,10),(600,18),(616,68),(606,128),(576,164),(540,174)],
  WH, SK, (SK,), (), 0.1, None),
 ("L_teeth", -30, (-26, -31, 114), (3, 2), 160,
  [(-40,330),(0,318),(100,288),(160,268),(250,232),(300,215),(330,182),(380,150),(420,140),(480,148),(500,95),(520,40),(560,10),(600,18),(616,68),(606,128),
   (570,168),(530,190),(480,250),(440,318),(390,336),(300,345),(240,372),(170,440),(100,470),(40,500),(0,520),(-40,540)],
  WH, SK, (SK,), (), 0.1, None),
 ("R_stud", 35, (-47, -22, 118.5), (3, 3), 120, [(627, 630), (622, 654), (609, 674), (589, 687), (565, 692), (541, 687), (521, 674), (508, 654), (503, 630), (508, 606), (521, 586), (541, 573), (565, 568), (589, 573), (609, 586), (622, 606)],
  WH, SK, (SK, BK), (), 0.1, None),
 ("L_ear", -70, (-20.85, -17.35, 123.4), (2, 2), 150,
  [(215,150),(140,250),(128,330),(160,430),(200,470),(300,500),(440,502),(455,450),(472,350),(482,250),(470,165),(400,148),(300,145)],
  SK, SK, (BK,), (), 0.05, None),
 ("L_stud", -70, (-20.85, -17.35, 123.4), (2, 2), 150, [(466, 292), (462, 310), (452, 326), (436, 336), (418, 340), (400, 336), (384, 326), (374, 310), (370, 292), (374, 274), (384, 258), (400, 248), (418, 244), (436, 248), (452, 258), (462, 274)],
  WH, SK, (SK, BK), (), 0.05, None),
 ("R_temple", 0, (-42.6, -36, 131.3), (2.4, 2.4), 150,
  [(-20,-20),(625,-20),(600,45),(520,72),(465,115),(420,170),(370,225),(330,268),(300,310),(275,370),(235,450),(205,520),(182,590),(152,650),(122,740),(-20,740)],
  BK, SK, (SK,), (BK,), 0.5, None),
 ("L_ear2", -55, (-21, -18, 124.5), (2.5, 3), 130,
  [(150,60),(260,80),(350,150),(445,215),(500,300),(530,400),(540,500),(530,600),(500,680),(440,705),(300,700),(220,680),(200,600),(180,450),(160,300),(150,150)],
  SK, SK, (BK,), (), 0.03, None),
 ("L_stud2", -55, (-21, -18, 124.5), (2.5, 3), 130, [(527, 515), (522, 539), (508, 560), (487, 574), (463, 579), (439, 574), (418, 560), (404, 539), (399, 515), (404, 491), (418, 470), (439, 456), (463, 451), (487, 456), (508, 470), (522, 491)],
  WH, SK, (SK, BK), (), 0.03, None),
 ("L_strand", -55, (-21, -18, 124.5), (2.5, 3), 130,
  [(-20,60),(150,60),(148,200),(140,330),(125,425),(100,430),(60,300),(-20,280)],
  BK, SK, (SK,), (), 0.03, None),
 ("L_flick", 0, (-24.2, -31, 126.2), (2, 1.3), 200,
  [(265,128),(440,118),(520,122),(568,133),(568,162),(505,182),(440,178),(330,168),(265,160)],
  BK, SK, (SK,), (), 0.04, None),
 ("teeth_band", -15, (-30.5, -34, 114.3), (5, 2.2), 110,
  [(445,334),(560,324),(700,320),(880,300),(960,264),(1010,234),(1045,207),(1090,177),(1097,207),(1093,257),(1050,265),(1000,326),(900,360),(820,414),(700,420),(580,414),(500,397),(450,365)],
  WH, SK, (SK,), (), 0.03, None),
 ("M_leg", -15, (36.5, -27, 63.5), (3.5, 2), 110,
  [(470,206),(503,188),(533,196),(536,334),(472,330),(466,262)],
  WH, SK, (BK,), (), 0.03, None),
 ("finger_tip", -25, (-40.5, -38, 106.3), (1.8, 1.8), 160,
  [(-20,235),(493,240),(498,330),(497,450),(492,600),(-20,600)],
  SK, SK, (6,), (), 0.02, None),
 ("handle_side", -25, (-40.5, -38, 106.3), (1.8, 1.8), 160,
  [(502,235),(620,235),(620,600),(500,600),(503,450),(504,330)],
  6, SK, (SK,), (), 0.02, None),
 ("L_brow", -30, (-25, -31, 128), (6, 3), 100,
  [(-60,445),(0,402),(100,352),(200,302),(300,252),(400,207),(500,172),(600,156),(680,170),(730,195),(752,224),(740,240),(700,251),(600,259),(520,269),
   (450,296),(350,346),(250,401),(150,461),(50,531),(-60,610)],
  BK, SK, (SK, BK), (SK, BK), 0.4, 15),
]
if "--feat" in sys.argv:
    i = sys.argv.index("--feat"); ns = {}; exec(open(sys.argv[i + 1], encoding="utf8").read(), ns); FEAT = ns["FEAT"]; del sys.argv[i:i + 2]
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
fa = [k for k in z if k not in ("v", "f", "l") and len(z[k]) == len(F)]; ex = {k: z[k] for k in fa}
only = sys.argv[3].split(",") if len(sys.argv) > 3 else None
def view(V, F, yaw, c, hw, hh, ppm, hide=()):
    kp = np.flatnonzero(~np.isin(L, hide)) if len(hide) else None
    E = RD.EmbreeIds(V, F if kp is None else F[kp]); d = RD.view_dir(*(yaw if isinstance(yaw, tuple) else (yaw, 0))); ids, fr = RD.ortho(E, None, d, c, hw, hh, ppm)
    if kp is not None: ids = np.where(ids >= 0, kp[np.clip(ids, 0, None)], -1)
    H, W = ids.shape; ok = ids >= 0; f = np.clip(ids, 0, None)
    xs = (np.arange(W) + 0.5) / ppm - hw; ys = hh - (np.arange(H) + 0.5) / ppm; gx, gy = np.meshgrid(xs, ys)
    P = c + gx[..., None] * fr["s"] + gy[..., None] * fr["u"]; T0 = V[F[f, 0]]; nf = np.cross(V[F[f, 1]] - T0, V[F[f, 2]] - T0)
    den = nf @ fr["d"]; den = np.where(np.abs(den) < 1e-12, 1e-12, den); dd = np.where(ok, ((T0 - P) * nf).sum(-1) / den, 1e9)
    return ids, fr, dd
for (nm, yaw, c, (hw, hh), ppm, pts, IN, OUT, ain, aout, zone_mm, xmin, *hd) in FEAT:
    hd = hd[0] if hd else ()
    if only and nm not in only: continue
    c = np.array(c, float); ids, fr, dd = view(V, F, yaw, c, hw, hh, ppm, hd); H, W = ids.shape
    oth = None
    if isinstance(pts, dict):   # v13: clay GEODESIC: seeds in / out / other (pixels); the edge = the deepest line of the groove between them
        k_ = pts.get("k", 1.0); ddc = np.where(ids >= 0, dd, dd[ids >= 0].max() + 3); rel = -(ddc - ndi.gaussian_filter(ddc, 0.25 * ppm))
        cost = np.clip(-ndi.gaussian_filter(rel, 0.03 * ppm), -0.05, 0.4); mk = np.zeros((H, W), np.int32); r_ = max(2, int(pts.get("r", 0.12) * ppm))
        for v_, nm_ in ((1, "in"), (2, "out"), (3, "other")):
            for (x_, y_) in pts.get(nm_, ()): cv2.circle(mk, (int(x_ * k_), int(y_ * k_)), r_, v_, -1)
        mk[ids < 0] = 0
        # geodesic fight between the seed sets: every pixel costs its length + 150 x groove depth; the edge falls inside the deepest groove
        from skimage.graph import MCP_Geometric
        jump = np.hypot(*np.gradient(ddc)) * ppm; cst = 1.0 + 150 * np.clip(cost - 0.012, 0, 0.3) / 0.1 + np.where(jump > 6, 60, 0); cst[ids < 0] = 1e4
        D = np.stack([MCP_Geometric(cst).find_costs(np.argwhere(mk == v_))[0] if ((mk == v_) & (ids >= 0)).any() else np.full((H, W), np.inf) for v_ in (1, 2, 3)])
        ws = D.argmin(0) + 1; ws[ids < 0] = 3; m = ndi.gaussian_filter((ws == 1).astype(np.float32), 0.05 * ppm) > 0.5; oth = ws == 3
        if "clip" in pts:   # hand-traced limit: outside it is OUT, not "other"
            cm_ = np.zeros((H, W), np.uint8); q_ = np.array(pts["clip"], float) * k_; tk_, _ = splprep(np.r_[q_, q_[:1]].T, s=len(q_) * 4.0, per=1)
            cv2.fillPoly(cm_, [np.array(splev(np.linspace(0, 1, 3000), tk_)).T.round().astype(np.int32)], 1); m &= cm_ > 0
        if "win" in pts:
            wm_ = np.zeros((H, W), np.uint8); cv2.fillPoly(wm_, [(np.array(pts["win"]) * k_).round().astype(np.int32)], 1); oth |= wm_ == 0
        lab_ = np.where(ids >= 0, L[np.clip(ids, 0, None)], 0); pv = np.array([[230,186,168],[28,28,32],[244,244,242],[1,56,123],[255,204,51],[140,151,157],[215,202,171],[241,179,192]], np.uint8)[lab_]
        ed = ws != ndi.maximum_filter(ws, 3); pv = pv.copy(); pv[ed] = (255, 0, 0); pv[mk == 1] = (0, 255, 0); pv[mk == 2] = (255, 0, 255); pv[(mk == 3) & (ids >= 0)] = (0, 200, 255)
        cv2.imwrite(f"dbg18/ws_{nm}.png", pv[..., ::-1])
    else:
        P = np.array(pts, float); tck, _ = splprep(np.r_[P, P[:1]].T, s=len(P) * 4.0, per=1); q = np.array(splev(np.linspace(0, 1, 2000), tck)).T
        m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [q.round().astype(np.int32)], 1); m = m > 0
        if nm in ("R_brow", "L_brow"): m = ndi.binary_dilation(m, iterations=max(1, int(0.08 * ppm)))      # v10: to the foot (bare_edge rows on the walls)
    sd = (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / ppm          # > 0 outside, mm
    zone = sd < zone_mm
    if xmin is not None: zone[:, :xmin] = False
    if oth is not None: zone &= ~oth
    def proj(Pt):
        r = Pt - c; return (r @ fr["s"] + hw) * ppm - 0.5, (hh - r @ fr["u"]) * ppm - 0.5, r @ fr["d"]
    def samp(img, x, y):
        return img[np.clip(np.round(y).astype(int), 0, H - 1), np.clip(np.round(x).astype(int), 0, W - 1)]
    x, y, t = proj(V); inw = (x >= 0) & (x < W - 1) & (y >= 0) & (y < H - 1)
    vis = np.zeros(len(V), bool); vis[inw] = (np.abs(t[inw] - samp(dd, x[inw], y[inw])) < 0.08) & samp(zone, x[inw], y[inw])
    fld = np.full(len(V), np.nan); fld[vis] = -samp(sd, x[vis], y[vis])                      # > 0 inside
    arrs = [L] + [ex[k] for k in fa]
    V, F, arrs, ncut = FT.cut_split(V, F, fld, arrs); L = arrs[0]; [ex.__setitem__(k, a) for k, a in zip(fa, arrs[1:])]
    ids2, _, dd2 = view(V, F, yaw, c, hw, hh, ppm, hd)
    C = V[F].mean(1); x, y, t = proj(C); inw = (x >= 0) & (x < W - 1) & (y >= 0) & (y < H - 1); idx = np.flatnonzero(inw)
    seen = np.zeros(len(F), bool); seen[np.unique(ids2[(ids2 >= 0) & zone])] = True
    idx = idx[seen[idx] | (np.abs(t[idx] - samp(dd2, x[idx], y[idx])) < 0.08)]
    idx = idx[samp(zone, x[idx], y[idx])]
    ins = samp(m, x[idx], y[idx]); new = np.where(ins, IN, OUT).astype(np.int16)
    if "lash" in nm:   # iris guard: black inside the convex hull of the eye white (seen in this view) and outside the lash shape stays black
        wm = np.zeros((H, W), np.uint8); okp = ids2 >= 0; wm[okp] = (L[ids2[okp]] == WH)
        cs, _ = cv2.findContours(wm, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        hull = np.zeros((H, W), np.uint8)
        if cs: cv2.fillPoly(hull, [cv2.convexHull(np.vstack(cs))], 1)
        irisg = (samp(hull, x[idx], y[idx]) > 0) & ~ins & (L[idx] == BK); new[irisg] = BK
    ok = np.where(ins, np.isin(L[idx], ain), np.isin(L[idx], aout)); idx, new = idx[ok], new[ok]
    ch = int((L[idx] != new).sum()); L[idx] = new
    pr = ex.get("protect", np.zeros(len(F), bool)).astype(bool); pr[idx[new == IN]] = True; ex["protect"] = pr
    print(f"{nm}: cut {ncut}, faces in zone {len(idx)}, changed {ch}, shape {m.sum() / ppm / ppm:.2f} mm2 (view)")
    cv2.imwrite(f"dbg18/{nm}_mask.png", (m * 255).astype(np.uint8))
np.savez(sys.argv[2], v=V.astype(np.float32), f=F.astype(np.int32), l=L, **ex)

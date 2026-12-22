"""m1_trace.py MESH.npz SPEC.json DBG.jpg : r8m, her RIGHT eye INNER corner (coordinator 2026-12-21: "make it WHITE ... white = the whole sculpted
almond, corner to corner").  The skin wedge under the band end is seen in the owner's FRONT camera (yaw 0), not in the face frame.
In that camera (centre C, PPM px/mm, ortho): recess = grey closing (0.5 mm) of the view height - the height (the opening interior between the
upper-lid underside and the lower-lid crease is a deep fold, the knob and the lid walls are not); opening = recess > TH inside the box
U0..U1 x V0..V1, plus the eye's white there; the component touching the white; holes filled; smoothed (gaussian SIG mm on its SDF); its
outline -> a retouch.py spec (skin -> white, deep DEEP mm = only faces seen from this camera, only_box = the box).  Debug picture: clay | paint
with the traced outline (yellow) and the box (cyan)."""
import sys, os, json
import numpy as np, cv2
from pathlib import Path
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD  # noqa
E_ = lambda k, d: float(os.environ.get(k, d))
C = np.array([float(t) for t in os.environ.get("C", "-34.15,-37.6,121.6").split(",")]); HW = E_("HW", 0.7); PPM = int(E_("PPM", 450))
YAW, EL = E_("YAW", 0), E_("EL", 0); TH = E_("TH", 0.10); SIG = E_("SIG", 0.02); DEEP = E_("DEEP", 0.15)
U0, U1, V0, V1 = [float(t) for t in os.environ.get("BOX", "-0.25,0.35,-0.22,0.12").split(",")]
PAL = np.array([(230, 186, 168), (28, 28, 32), (244, 244, 242), (1, 56, 123), (255, 204, 51), (140, 151, 157), (215, 202, 171), (241, 179, 192)], float)
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(int)
N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-30)
ids, fr = RD.ortho(RD.EmbreeIds(V, F), None, RD.view_dir(YAW, EL), C, HW, HW, PPM)
ok = ids >= 0; f = np.clip(ids, 0, None); Hh, Ww = ids.shape
gx, gy = np.meshgrid((np.arange(Ww) + 0.5) / PPM - HW, HW - (np.arange(Hh) + 0.5) / PPM)
org = C + gx[..., None] * fr["s"] + gy[..., None] * fr["u"] - fr["d"] * 1000.0; nf = N[f]; dn = nf @ fr["d"]
tt = (((V[F[f, 0]] - org) * nf).sum(-1)) / np.where(np.abs(dn) > 1e-9, dn, 1e-9); hit = org + tt[..., None] * fr["d"]
h = np.where(ok, -((hit - C) @ fr["d"]), np.nan); h = np.nan_to_num(h, nan=np.nanmin(h)); k = int(0.5 * PPM) | 1
rec = ndi.grey_closing(h, size=(k, k)) - h
lab = np.where(ok, L[f], -1); box = (gx >= U0) & (gx <= U1) & (gy >= V0) & (gy <= V1)
m = ((rec > TH) & ok & (lab != 1) | (lab == 2)) & box
cc, n = ndi.label(m); keep = np.unique(cc[((lab == 2) | (lab == 0)) & m]); keep = keep[keep > 0]; m = np.isin(cc, keep); m = ndi.binary_fill_holes(m)
if int(E_("CREASE", 0)):   # r8m v2: the opening = between the band's lower edge and the LOWER-LID MARGIN = the valley bottom of the recess below the
    # white (per column the max of the recess between the white's lower edge and V0), one robust quadratic pinned at the corner tip
    jj = np.flatnonzero(((rec > TH) & ok & box).any(0)); jt = jj.max(); ic = np.flatnonzero((rec[:, jt] > TH) & box[:, jt]); uc, vc = gx[0, jt], gy[int(ic.mean()), 0]
    xs, ys = [], []
    for j in range(Ww):
        if not box[0, j] and not box[:, j].any(): continue
        if gx[0, j] > uc - 0.02: continue
        col = np.flatnonzero(box[:, j]); wh = np.flatnonzero((lab[:, j] == 2) & box[:, j])
        top = wh.max() if len(wh) else np.flatnonzero((lab[:, j] == 1) & box[:, j]).max() if ((lab[:, j] == 1) & box[:, j]).any() else col.min()
        cand = np.arange(top + 1, col.max() + 1)
        if not len(cand): continue
        i = cand[np.argmax(rec[cand, j])]
        if rec[i, j] > 0.03: xs.append(gx[0, j]); ys.append(gy[i, 0])
    xs, ys = np.array(xs + [uc] * 20), np.array(ys + [vc] * 20); w_ = np.ones(len(xs), bool)
    for it in range(3):
        cf = np.polyfit(xs[w_], ys[w_], 2); r_ = np.abs(ys - np.polyval(cf, xs)); w_ = r_ <= max(np.percentile(r_, 85), 0.01)
    low = np.polyval(cf, gx[0]); bk = (lab == 1) & box
    jb = np.flatnonzero(bk.any(0)).max(); ub = gx[0, jb] - 0.01; vb = gy[np.flatnonzero(bk[:, jb]).max(), 0]
    upl = np.full(Ww, 9.0)
    for j in range(Ww):
        b_ = np.flatnonzero(bk[:, j])
        if len(b_): upl[j] = gy[b_.max(), 0] + 0.02            # up to (into) the band's lower edge; black is never changed
    jr = gx[0] >= ub; upl[jr] = vb + (vc - vb) * np.clip((gx[0, jr] - ub) / max(uc - ub, 1e-6), 0, 1)
    m = ok & box & (gy >= low[None, :]) & (gy <= upl[None, :]) & (gx <= uc) & (lab != 1)
    m = ndi.binary_opening(m, iterations=2); m = ndi.binary_fill_holes(m)
    rep0 = dict(corner_tip_uv=[round(float(uc), 3), round(float(vc), 3)], band_tip_uv=[round(float(ub), 3), round(float(vb), 3)],
                margin_fit=dict(points=int(len(xs) - 20), resid_p50_p90=[round(float(np.percentile(r_[:-20], 50)), 3), round(float(np.percentile(r_[:-20], 90)), 3)],
                                v_at=[round(float(np.polyval(cf, u_)), 3) for u_ in (-0.5, -0.3, -0.1, 0.1, 0.2)]))
elif int(E_("LOWFIT", 1)):   # lower edge = the eye white's own lower edge (the lower-lid margin), carried straight to the opening's corner tip:
    jj = np.flatnonzero(m.any(0)); jt = jj.max(); ic = np.flatnonzero(m[:, jt]); uc, vc = gx[0, jt], gy[int(ic.mean()), 0]   # the knob / lower lid stay skin
    wcol = np.flatnonzero(((lab == 2) & box).any(0)); low = np.full(Ww, np.nan)
    for j in wcol: low[j] = gy[np.flatnonzero((lab[:, j] == 2) & box[:, j]).max(), 0]
    jw = wcol.max(); lw = ndi.median_filter(low[wcol], 5); low[wcol] = lw; uw, vw = gx[0, jw], low[jw]
    jr = np.arange(jw + 1, Ww); low[jr] = vw + (vc - vw) * np.clip((gx[0, jr] - uw) / max(uc - uw, 1e-6), 0, 1)
    low = np.where(np.isfinite(low), low, np.nanmin(low)); m &= gy >= low[None, :] - 0.005; m &= gx <= uc + 0.005
    if int(E_("POINT", 1)):   # clean point: above, a straight line from the band tip's lower side down to the corner tip
        bk = (lab == 1) & box; jb = np.flatnonzero(bk.any(0)).max(); ub = gx[0, jb] - 0.01; vb = gy[np.flatnonzero(bk[:, jb]).max(), 0]
        up = vb + (vc - vb) * np.clip((gx - ub) / max(uc - ub, 1e-6), 0, 1); m &= (gx < ub) | (gy <= up + 0.003); rep_pt = [round(float(ub), 3), round(float(vb), 3)]
    m = ndi.binary_fill_holes(m); rep0 = dict(band_tip_uv=rep_pt if int(E_("POINT", 1)) else None, corner_tip_uv=[round(float(uc), 3), round(float(vc), 3)], white_lower_right_uv=[round(float(uw), 3), round(float(vw), 3)])
else:
    rep0 = {}
    if int(E_("POINT2", 0)):   # r8m: recess-only opening, then a clean point at the corner: a straight upper line from the band tip down to the
        jj = np.flatnonzero(m.any(0)); jt = jj.max(); ic = np.flatnonzero(m[:, jt]); uc, vc = gx[0, jt], gy[int(ic.max()), 0]   # recess's lowest-right tip
        bk = (lab == 1) & box; jb = np.flatnonzero(bk.any(0)).max(); ub = gx[0, jb] - 0.01; vb = gy[np.flatnonzero(bk[:, jb]).max(), 0]
        up = vb + (vc - vb) * np.clip((gx - ub) / max(uc - ub, 1e-6), 0, 1); m &= (gx < ub) | (gy <= up + 0.003); m = ndi.binary_fill_holes(m)
        rep0 = dict(corner_tip_uv=[round(float(uc), 3), round(float(vc), 3)], band_tip_uv=[round(float(ub), 3), round(float(vb), 3)])
sd = ndi.gaussian_filter((ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / PPM, SIG * PPM); m2 = (sd < 0) & box
cs, _ = cv2.findContours(m2.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
def skin_in(cn):
    mm = np.zeros(m2.shape, np.uint8); cv2.fillPoly(mm, [cn], 1); return int(((mm > 0) & (lab == 0)).sum())
cnt = max(cs, key=skin_in)[:, 0, :]   # r8m: the component holding the skin wedge (the band's hook splits it from the white)
mm = np.zeros(m2.shape, np.uint8); cv2.fillPoly(mm, [cnt.reshape(-1, 1, 2)], 1); m2 = m2 & (mm > 0)
cnt = cv2.approxPolyDP(cnt.reshape(-1, 1, 2), 0.6, True)[:, 0, :]
poly = [[round(float((x + 0.5) / PPM - HW), 4), round(float(HW - (y + 0.5) / PPM), 4)] for x, y in cnt]
new_skin = m2 & (lab == 0)
rep = dict(**rep0, polygon_points=len(poly), skin_px_to_white_mm2=round(float(new_skin.sum()) / PPM ** 2, 4), u_max_of_opening=round(float(gx[m2].max()), 3),
           v_range=[round(float(gy[m2 & (gx > -0.1)].min()), 3), round(float(gy[m2 & (gx > -0.1)].max()), 3)])
spec = [{"name": "r8m: her RIGHT eye inner corner: skin wedge inside the clay opening (recess > %.2f mm, front camera) -> white" % TH,
         "view": [float(C[0]), float(C[1]), float(C[2]), YAW, EL], "half": HW, "poly": poly, "from": [0], "to": 2, "deep": DEEP, "only_box": [U0, U1, V0, V1]}]
json.dump(spec, open(sys.argv[2], "w"), indent=1); print(json.dumps(rep))
ld = -fr["d"] * 0.75 + fr["u"] * 0.55 - fr["s"] * 0.2; ld /= np.linalg.norm(ld); kk = np.where(ok, 0.3 + 0.7 * np.clip(N[f] @ ld, 0, 1), 1.0)
ims = []
for im in (np.repeat((200 * kk)[..., None], 3, 2), np.where(ok[..., None], PAL[L[f]] * kk[..., None], 255), np.repeat((255 * (1 - np.clip(rec / 0.25, 0, 1)))[..., None], 3, 2)):
    im = np.clip(im, 0, 255).astype(np.uint8).copy(); cv2.polylines(im, [cnt.reshape(-1, 1, 2).astype(np.int32)], True, (255, 230, 0), 1)
    bx = np.flatnonzero(box.any(0)); by = np.flatnonzero(box.any(1)); cv2.rectangle(im, (int(bx.min()), int(by.min())), (int(bx.max()), int(by.max())), (0, 200, 255), 1)
    im[new_skin & (np.indices(new_skin.shape).sum(0) % 4 == 0)] = (255, 0, 255); ims.append(im)
cv2.imwrite(sys.argv[3], cv2.resize(np.hstack(ims), None, fx=1.5, fy=1.5, interpolation=cv2.INTER_NEAREST)[..., ::-1], [1, 92])
# ---- apply (r8m): retouch.py's 50 px/mm grid + 0.08 mm blur erased this 0.25 x 0.12 mm wedge (0.00 mm2), so the cut is made here at PPM:
# vertices seen from this camera (height >= surface - DEEP) get the outline's SDF, conforming cut, SKIN faces inside -> WHITE.
if len(sys.argv) > 4:
    sys.path.insert(0, str(ROOT / "scripts")); from face_trace import cut_split
    sdo = np.where(m2, -1, 1) * 0 + ndi.gaussian_filter((ndi.distance_transform_edt(~m2) - ndi.distance_transform_edt(m2)) / PPM, 0.5)
    hpx = np.where(ok, h, -99.0)
    def field(X):
        xy = RD.project(fr, X); s_ = ndi.map_coordinates(sdo, [xy[:, 1], xy[:, 0]], order=1, cval=9.0)
        hs = ndi.map_coordinates(hpx, [xy[:, 1], xy[:, 0]], order=0, cval=-99.0); hx = -((X - C) @ fr["d"])
        uu = (xy[:, 0] + 0.5) / PPM - HW; vv = HW - (xy[:, 1] + 0.5) / PPM
        s_[(hx < hs - DEEP) | (uu < U0) | (uu > U1) | (vv < V0) | (vv > V1)] = np.nan; return s_
    near = np.linalg.norm(V - C, axis=1) < HW * 1.5; sv = np.full(len(V), np.nan); sv[near] = field(V[near])
    ex = [k_ for k_ in z.files if k_ not in ("v", "f", "l") and z[k_].shape[:1] == (len(F),)]
    V2, F2, arrs, ncut = cut_split(V, F, sv, [L] + [z[k_] for k_ in ex], tmin=0.06); L2 = arrs[0].copy()
    Cc = V2[F2].mean(1); nc = np.flatnonzero(np.linalg.norm(Cc - C, axis=1) < HW * 1.5); t_ = field(Cc[nc])
    Ar = 0.5 * np.linalg.norm(np.cross(V2[F2[nc, 1]] - V2[F2[nc, 0]], V2[F2[nc, 2]] - V2[F2[nc, 0]]), axis=1)
    w = np.isfinite(t_) & (t_ < 0) & (L2[nc] == 0); L2[nc[w]] = 2
    out = {"v": V2, "f": F2.astype(np.int32), "l": L2.astype(np.int16)}
    out.update(dict(zip(ex, arrs[1:])))
    for k_ in z.files:
        if k_ not in out: out[k_] = z[k_]
    np.savez(sys.argv[4], **out); print(json.dumps({"cuts": int(ncut), "skin_to_white_mm2": round(float(Ar[w].sum()), 4), "faces": int(len(F2))}))

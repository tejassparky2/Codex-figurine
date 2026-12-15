"""r1e e1 EYES (owner 2026-12-15 on r1d: "Fix eye", circle round both eyes: the irises sat high with white below, he looked
like he was rolling his eyes up; the art looks at the viewer with relaxed lids).  Copy of color_r1c/c1_eyes.py (same clay
opening, same conforming cuts, no lower lash) with the PROVEN semi-real iris rule of couple_green_saree port_r1g
pg1_design.py (RULES 4.10):
  opening = r1b e1 CLAY opening (opened 0.25 mm, largest piece, smoothed 0.04 mm)  [CLAY decides the edge]
  iris d  = IRIS_F (0.45) x the mean clay opening width of both eyes (same size both eyes)
  iris centre: HID (17 %) of the iris height under the upper lid at its own column; then centred on that row inside
          the opening (equal white both sides = straight gaze at the viewer, both eyes the same; art looks at the
          viewer); the lower lid clips what is left (relaxed lids, iris clipped by both lids, no white under it)
  lash    = LASH (0.45 mm) band above the opening + the r1c outer-tip wing (no wrap below the tip); no lower lash
in IN.npz -> OUT.npz ; writes check/e1_design.png, work/e1.json"""
import sys, json, os
from pathlib import Path
HE = Path(__file__).resolve().parent
sys.path.insert(0, str(HE.parent / "color_r1c"))
import numpy as np, r
from scipy import ndimage as ndi
from PIL import Image
PPM = 80
E = lambda k, d: float(os.environ.get(k, d))  # noqa
IRIS_F, HID, LASH = E("IRIS_F", 0.45), E("HID", 0.17), E("LASH", 0.45)
src, dst = sys.argv[1], sys.argv[2]
s4 = json.load(open(r.R1 / "work/s4.json"))
z, V, F, L = r.load(src)
masks, grids = {}, {}
for e in ("eye_l", "eye_r"):
    m = np.load(r.B1 / f"open_{e}.npy")
    m = ndi.binary_opening(m, structure=r.disk(0.25 * PPM)) & m
    lb, k = ndi.label(m)
    if k > 1: m = lb == 1 + int(np.argmax(ndi.sum(m, lb, range(1, k + 1))))
    m = ndi.gaussian_filter(m.astype(float), 0.04 * PPM) > 0.5
    masks[e] = m
info = {"IRIS_F": IRIS_F, "HID": HID, "LASH": LASH}
dbg = []
Wd = {}
for e in ("eye_l", "eye_r"):
    c = V[F].mean(1); a, b, hh = r.abh(c)
    ia, ib = s4["eyes"][e]["iris_centre_ab"]
    keep = (np.abs(a - ia) < 6) & (np.abs(b - ib) < 6) & (hh > -6)
    rr = r.RL.relief(V, F, (ia, ib), 3.6, PPM, rad=0.8, ball=4.0, keep=keep)
    grids[e] = rr["g"]
    g = rr["g"]; A = g["a"]; m = masks[e]
    Wd[e] = float(A[m].max() - A[m].min())
RI = IRIS_F * float(np.mean(list(Wd.values()))) / 2
info["iris_r"] = round(RI, 3); info["W_open"] = {k: round(v, 3) for k, v in Wd.items()}
for e in ("eye_l", "eye_r"):
    c = V[F].mean(1); a, b, hh = r.abh(c)
    ia, ib = s4["eyes"][e]["iris_centre_ab"]
    keep = (np.abs(a - ia) < 6) & (np.abs(b - ib) < 6) & (hh > -6)
    g = r.RL.relief(V, F, (ia, ib), 3.6, PPM, rad=0.8, ball=4.0, keep=keep)["g"]     # on the current mesh (fids)
    A, B = g["a"], g["b"]; ok = g["fid"] >= 0; m = masks[e]
    Acol = np.nanmean(np.where(np.isfinite(A), A, np.nan), 0)
    cols = m.any(0)
    btop = np.full(m.shape[1], np.nan); bbot = np.full(m.shape[1], np.nan)
    for j in np.flatnonzero(cols):
        bb = B[m[:, j], j]; btop[j] = np.nanmax(bb); bbot[j] = np.nanmin(bb)
    # iris centre: start at the opening centre column; iterate row (HID under the top) and column (centred on the row)
    j = int(np.nanargmin(np.abs(Acol - 0.5 * (A[m].max() + A[m].min()))))
    for _ in range(8):
        icb = float(btop[j] - RI + 2 * HID * RI)
        row = int(np.nanargmin(np.abs(np.nanmean(np.where(np.isfinite(B), B, np.nan), 1) - icb)))
        inside = np.flatnonzero(m[row])
        ica = float(0.5 * (A[row, inside.min()] + A[row, inside.max()]))
        j = int(np.nanargmin(np.abs(Acol - ica)))
    iris = m & (np.hypot(A - ica, B - icb) < RI)
    white = m & ~iris
    top = np.where(cols, np.argmax(m, 0), -1); bot = np.where(cols, m.shape[0] - 1 - np.argmax(m[::-1], 0), -1)
    yy = np.arange(m.shape[0])[:, None]
    dist = ndi.distance_transform_edt(~m) / PPM
    above = cols[None, :] & (yy < top[None, :]); below = cols[None, :] & (yy > bot[None, :])
    ia0 = s4["eyes"][e]["iris_centre_ab"][0]
    outer = (A < A[m].min() + 0.05) if ia0 < 0 else (A > A[m].max() - 0.05)
    tipc = np.argmin(np.where(m.any(0), A[0], np.inf)) if ia0 < 0 else np.argmax(np.where(m.any(0), A[0], -np.inf))
    tipr = float(np.mean(np.flatnonzero(m[:, tipc])))
    outer &= yy <= tipr + 0.02 * PPM
    up = (above | (outer & ~below)) & (dist <= LASH)
    up = ndi.gaussian_filter(up.astype(float), 0.04 * PPM) > 0.5
    blk = iris | up
    zone = (ndi.binary_dilation(m | up, iterations=int(0.5 * PPM)) | (below & (dist < 0.9))) & ok
    # brow guard: black pixels in the zone farther than LASH + 0.15 mm above the opening are never reset
    Lim = np.where(ok, L[np.maximum(g["fid"], 0)], -1)
    guard = (Lim == r.BLACK) & ~ndi.binary_dilation(m | up, iterations=int(0.15 * PPM)) & above
    info.setdefault("brow_guard_px", {})[e] = int((guard & zone).sum())
    zone &= ~guard
    S_W = r.sdf(white, PPM); S_B = r.sdf(blk, PPM)
    vis = r.vis_faces(V, F, g, ZT=0.2, ndot=-0.2)
    x, y = r.hmap.to_px(g, c); xi = np.clip(np.round(x).astype(int), 0, g["W"] - 1); yi = np.clip(np.round(y).astype(int), 0, g["W"] - 1)
    inb = (x >= 0) & (y >= 0) & (x < g["W"]) & (y < g["W"])
    inz = inb & zone[yi, xi] & vis & np.isin(L, [r.SKIN, r.BLACK, r.WHITE])
    vx = np.zeros(len(V), bool); vx[F[inz].ravel()] = True
    z, fmW, inz2, n1 = r.design_cut(z, S_W, g, inz, vx)
    V = z["v"].astype(float); F = z["f"].astype(np.int64)
    vx = np.zeros(len(V), bool); vx[F[inz2].ravel()] = True
    z, fmB, inz3, n2 = r.design_cut(z, S_B, g, inz2, vx)
    V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
    sw = np.full(len(V), np.nan); sb = np.full(len(V), np.nan); vx = np.zeros(len(V), bool); vx[F[inz3].ravel()] = True
    sw[vx] = r.hmap.sample(S_W, g, V[vx]); sb[vx] = r.hmap.sample(S_B, g, V[vx])
    fw = np.nanmean(sw[F], 1); fb = np.nanmean(sb[F], 1)
    Af = r.job.areas(V, F)
    newL = np.where(fw < 0, r.WHITE, np.where(fb < 0, r.BLACK, r.SKIN))
    ch = inz3 & np.isfinite(fw) & np.isfinite(fb)
    before = {k: round(float(Af[ch & (L == k)].sum()), 3) for k in (0, 1, 2)}
    L[ch] = newL[ch]
    z["l"] = L.astype(np.uint8)
    if "protect" in z:
        P = z["protect"].astype(bool); P[ch] = True; z["protect"] = P
    after = {k: round(float(Af[ch & (L == k)].sum()), 3) for k in (0, 1, 2)}
    jc = int(np.nanargmin(np.abs(Acol - ica)))
    rowc = int(np.nanargmin(np.abs(np.nanmean(np.where(np.isfinite(B), B, np.nan), 1) - icb)))
    wr = white[rowc]; ic_cols = np.flatnonzero(iris[rowc])
    info[e] = {"cuts": [n1, n2], "zone_before": before, "zone_after": after, "iris_centre_ab": [round(ica, 3), round(icb, 3)],
               "open_top_bot_at_iris": [round(float(btop[jc]), 3), round(float(bbot[jc]), 3)],
               "iris_hidden_top_pct": round(100 * max(0.0, icb + RI - btop[jc]) / (2 * RI), 1),
               "iris_hidden_bottom_pct": round(100 * max(0.0, bbot[jc] - (icb - RI)) / (2 * RI), 1),
               "white_sides_mm": [round(float(wr[:ic_cols.min()].sum()) / PPM, 3), round(float(wr[ic_cols.max() + 1:].sum()) / PPM, 3)],
               "iris_d_over_open_W": round(2 * RI / Wd[e], 3),
               "white_mm2_2d": round(float(white.sum()) / PPM ** 2, 3), "iris_mm2_2d": round(float(iris.sum()) / PPM ** 2, 3),
               "upper_lash_mm2": round(float(up.sum()) / PPM ** 2, 3)}
    img = np.full(m.shape + (3,), (230, 186, 168), np.uint8); img[~ok] = (200, 200, 200)
    img[(Lim == r.BLACK) & ~zone] = (90, 90, 90); img[white] = (244, 244, 244); img[blk] = (20, 20, 22)
    dbg.append(img)
Image.fromarray(np.concatenate(dbg, 1)).save(HE / "check/e1_design.png")
np.savez(dst, **z)
json.dump(info, open(HE / "work/e1.json", "w"), indent=1); print(json.dumps(info))

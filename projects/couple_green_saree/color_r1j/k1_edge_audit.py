"""r1j phase 2, step 1: do the colour boundaries follow the sculpted creases?  (C1 / C5 / C6 / C7, B4)
Height-map version of the brow test (j1/j2), over the whole part: views at yaw 0..330 step 30 x elevation -35 / 0 / +35
x z-bands of BAND mm, each a near-orthographic hmap.Proj at PPM px/mm looking at the band centre (on the part's
vertical axis).  Per view:
  crease = blurred Laplacian of the height map (hmap.crease 0.04 mm, blur 1.5 px: the brow-ring settings);
  strong crease = crease > T_CR (the brow foot rings read 4-10, flat skin noise < 1.5);
  boundary pixels = label changes between 4-neighbours on the same surface (|dH| < 0.25 mm, not next to background),
  facing the camera (normal . view > 0.7), not on protected faces (eye designs, frame, brows);
  d = distance to the nearest strong-crease pixel;  ON d <= 0.3 mm;  OFF 0.3 < d <= 0.8 (a crease runs nearby
  but the colour edge is not on it);  NO-CREASE d > 0.8 (designed line: judged by smoothness, not here).
OFF pixels grouped per label pair (2D components after a 0.25 mm closing), runs >= MIN_RUN mm kept as spots, then
spots from different views merged in 3D (within 1.5 mm, same pair; the most frontal view kept).
-> check/edge_audit_<who>_<TAG>.json (per pair ON / OFF / NO-CREASE share of boundary length, spot list) and
   work/edge_audit_<who>_<TAG>.npz (per spot crop pictures are made by k2).  usage: k1_edge_audit.py TAG [who ...]"""
import sys, json, time, math
import numpy as np, cv2
from scipy import ndimage as ndi
import j_common as jc
from j_common import hc, r6, hmap

TAG = sys.argv[1] if len(sys.argv) > 1 else "j"
WHO = sys.argv[2:] or ["groom", "bride"]
PPM, BAND, T_CR = 40, 50.0, 3.0
ON_MM, OFF_MM, MIN_RUN = 0.3, 0.8, 1.0
NAMES = ["skin", "black", "white", "gold", "green", "red"]


def protect_mask(who, z, m):
    """eye designs + frame (masks) + brows (black in the face-frame brow boxes, j2/j3 region)."""
    V, F, L = z["V"], z["f"], z["l"]
    a, b, h = hc.abh(who, V[F].mean(1))
    brow = (L == 1) & (np.abs(a) > 0.0) & (np.abs(a) < 9.0) & (b > 0.6) & (b < 5.0) & (h > -4.0) & ~m["frame"]
    return m["eye"] | m["frame"] | brow


def views(z):
    """el 0 at every 30 deg of yaw, el +-35 at every 60 deg (24 views per band).  The view square fits the part's
    horizontal radius (first run used band half + 25 mm = 100 mm squares, 16 M px per view: the bride did not finish
    in 15 min)."""
    V = z["V"]; lo, hi = V[:, 2].min(), V[:, 2].max()
    cx, cy = (V[:, 0].min() + V[:, 0].max()) / 2, (V[:, 1].min() + V[:, 1].max()) / 2
    rxy = float(np.max(np.hypot(V[:, 0] - cx, V[:, 1] - cy)))
    nb = int(math.ceil((hi - lo) / BAND))
    for k in range(nb):
        zc = lo + (k + 0.5) * (hi - lo) / nb
        for el in (-35, 0, 35):
            for yaw in range(0, 360, 30 if el == 0 else 60):
                ya, e = math.radians(yaw), math.radians(el)
                # camera looks along -n; yaw 0 = from the front (-Y)
                n = np.array([math.sin(ya) * math.cos(e), -math.cos(ya) * math.cos(e), math.sin(e)])
                yield dict(c=np.array([cx, cy, zc]), n=n, yaw=yaw, el=el, band=k, half=max((hi - lo) / nb / 2 + 1.0, rxy + 1.0))


def run_view(z, prot, vw, Nf):
    V, F, L = z["V"], z["f"], z["l"]
    up = [0, 0, 1] if abs(vw["el"]) < 80 else [0, 1, 0]
    pr = hmap.Proj(V, F, vw["c"] + vw["n"] * 60, vw["n"], up, vw["half"], PPM)
    ids = pr.ids; ok = ids >= 0; fid = np.maximum(ids, 0)
    H = pr.H
    Lim = np.where(ok, L[fid], -1)
    facing = ok & ((Nf[fid] @ vw["n"]) > 0.7)
    pim = ok & prot[fid]
    cr = hmap.crease(H, PPM, 0.04)
    cr = cv2.GaussianBlur(np.clip(np.nan_to_num(cr), 0, 20).astype(np.float32), (0, 0), 1.5)
    strong = (cr > T_CR) & ok
    Hn = np.nan_to_num(H, nan=-1e9)
    bd = np.zeros(H.shape, bool); pair = np.full(H.shape, -1, np.int32)
    for dy, dx in ((0, 1), (1, 0)):
        A_ = Lim[:H.shape[0] - dy, :H.shape[1] - dx]; B_ = Lim[dy:, dx:]
        hA = Hn[:H.shape[0] - dy, :H.shape[1] - dx]; hB = Hn[dy:, dx:]
        e = (A_ >= 0) & (B_ >= 0) & (A_ != B_) & (np.abs(hA - hB) < 0.25)
        p_ = np.minimum(A_, B_) * 10 + np.maximum(A_, B_)
        sl = (slice(0, H.shape[0] - dy), slice(0, H.shape[1] - dx))
        bd[sl] |= e; pair[sl] = np.where(e, p_, pair[sl])
    bg = cv2.dilate((~ok).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    bd &= facing & ~(cv2.dilate(pim.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0) & ~bg
    if not bd.any():
        return [], {}
    dist = cv2.distanceTransform((~strong).astype(np.uint8), cv2.DIST_L2, 5) / PPM
    d = dist[bd]; pr_ = pair[bd]
    stats = {}
    for pp in np.unique(pr_):
        k = pr_ == pp
        stats[int(pp)] = [int(k.sum()), int((k & (d <= ON_MM)).sum()), int((k & (d > ON_MM) & (d <= OFF_MM)).sum())]
    off = bd & (dist > ON_MM) & (dist <= OFF_MM)
    spots = []
    for pp in np.unique(pair[off]):
        o = off & (pair == pp)
        ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(0.25 * PPM) + 1,) * 2)
        o8 = o.astype(np.uint8)
        lb, k = ndi.label((cv2.morphologyEx(o8, cv2.MORPH_CLOSE, ker) > 0) & (cv2.dilate(o8, ker) > 0))
        if k == 0:
            continue
        cnt = ndi.sum(o, lb, range(1, k + 1))
        for i in np.flatnonzero(cnt / PPM >= MIN_RUN):
            r = (lb == i + 1) & o
            ys, xs = np.nonzero(r)
            P = pr.P[ys, xs]
            spots.append(dict(pair=f"{NAMES[pp // 10]}|{NAMES[pp % 10]}", pp=int(pp), run_mm=round(float(cnt[i]) / PPM, 2),
                              d_med=round(float(np.median(dist[r])), 3), at=np.round(np.nanmean(P, 0), 2).tolist(),
                              yaw=vw["yaw"], el=vw["el"], band=vw["band"],
                              facing=round(float(np.mean(Nf[pr.ids[ys, xs]] @ vw["n"])), 3)))
    return spots, stats


def merge(spots):
    spots = sorted(spots, key=lambda s: -s["facing"])
    out = []
    for s in spots:
        for o in out:
            if o["pp"] == s["pp"] and np.linalg.norm(np.subtract(o["at"], s["at"])) < 1.5:
                o["views"] += 1; o["run_mm"] = max(o["run_mm"], s["run_mm"]); break
        else:
            s = dict(s); s["views"] = 1; out.append(s)
    return sorted(out, key=lambda s: -s["run_mm"])


if __name__ == "__main__":
    for who in WHO:
        t0 = time.time()
        z, m = jc.load_j(who, TAG) if TAG != "r1h" else jc.load_in(who)
        prot = protect_mask(who, z, m)
        Nf = r6.normals(z["V"], z["f"])[0]
        allsp, tot = [], {}
        for iv, vw in enumerate(views(z)):
            if iv % 24 == 0:
                print(who, "band", vw["band"], f"{time.time() - t0:.0f} s", flush=True)
            sp, st = run_view(z, prot, vw, Nf)
            allsp += sp
            for k, v in st.items():
                tot.setdefault(k, [0, 0, 0]); tot[k] = [a + b for a, b in zip(tot[k], v)]
        spots = merge(allsp)
        per = {f"{NAMES[k // 10]}|{NAMES[k % 10]}": dict(px=v[0], on_pct=round(100 * v[1] / v[0], 1), off_pct=round(100 * v[2] / v[0], 1),
                                                          nocrease_pct=round(100 * (v[0] - v[1] - v[2]) / v[0], 1)) for k, v in sorted(tot.items())}
        rep = dict(per_pair=per, spots=spots, settings=dict(PPM=PPM, BAND=BAND, T_CR=T_CR, ON_MM=ON_MM, OFF_MM=OFF_MM, MIN_RUN=MIN_RUN))
        json.dump(rep, open(jc.CHK / f"edge_audit_{who}_{TAG}.json", "w"), indent=1)
        print(who, f"{time.time() - t0:.0f} s", json.dumps(per), flush=True)
        print(f"  {len(spots)} OFF spots (merged from {len(allsp)})")
        for s in spots[:30]:
            print("   ", json.dumps(s))

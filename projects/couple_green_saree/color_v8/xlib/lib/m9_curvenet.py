"""m9: ONE shared boundary-curve network, fitted, then compiled ONCE (ChatGPT sections 4-5).
  1. every black|skin boundary chain outside the eye zone and the fixed faces (brows, hairline, sideburns, back hair)
     is one curve owned once, left = black, right = skin; open chains are PINNED at their ends (the junction points
     where they meet the eye zone / glasses / crop edge are shared and never move);
  2. each curve point may move across the curve by delta in [-0.40, 0.40] mm (41 steps).  cost per point =
     w * |art signed distance| / 0.1 mm  (art dark mask warped onto the front render, thin-plate on 478 landmarks)
     + (1 - w) * beta * (1 - valley)      (relief: foot-of-pad valley, mean curvature on a smoothed copy)
     + gamma * |delta|;  w = visible x ramp(n.v)^2 (0 below cos 0.25, 1 above 0.70) x registration confidence;
     where w is tiny the art never decides (UNKNOWN -> relief + stay).  Dynamic programming along the curve with
     lambda * |delta_i - delta_i-1| (global per curve), then a Gaussian along the arc (sigma 0.06 mm) and a ramp to 0
     over 0.3 mm at pinned ends;
  3. compile once: signed distance across the fitted curves -> one conforming cut (cut.split), faces in the 0.45 mm
     corridor take black / skin by side; everything outside the corridor is FROZEN.
usage: m9_curvenet.py WHO [--inp npz] [--out npz] [--beta 1.0] [--gamma 2.0] [--lam 30]"""
import sys, json, time, argparse, warnings
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d, distance_transform_edt, map_coordinates
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

ap = argparse.ArgumentParser()
ap.add_argument("who"); ap.add_argument("--inp"); ap.add_argument("--out")
ap.add_argument("--beta", type=float, default=1.0); ap.add_argument("--gamma", type=float, default=2.0)
ap.add_argument("--lam", type=float, default=30.0); ap.add_argument("--reach", type=float, default=0.40)
ap.add_argument("--sigma", type=float, default=0.06)
ap.add_argument("--freeze", action="store_true",
                help="leave curves the art cannot see alone: chains with no art weight are skipped, unseen points pinned")
a = ap.parse_args()
who = a.who
t0 = time.time()
d = C.load(a.inp or C.X / f"base/{who}.npz")
V, F, L = d["v"], d["f"], d["l"].astype(np.int64)
fx = C.fixed_mask(d, who)
ez = C.eye_zone(d, who, 2.4)
may = ~fx & ~ez & np.isin(L, [C.BLACK, C.SKIN])
import csmooth, rv
chains, topo, eid = csmooth.get_chains(V, F, L, may, C.BLACK, C.SKIN)
chains = [c for c in chains if c["length"] >= 0.6]
# camera, art signed distance, view weights
lk = C.look(d)
lab, ids, cam = C.label_image(lk, d, who)
H_, W_ = ids.shape
ppm = C.PPM_FRONT
z = np.load(C.X / f"base/artcls_{who}.npz"); acls = z["cls"]; R = z["R"]
rois = C.feature_rois(R, ids.shape, ppm)
dark = (acls == C.BLACK)
sdf = (distance_transform_edt(~dark) - distance_transform_edt(dark)) / ppm      # + outside dark, - inside (mm)
wimg, cosv = C.view_weights(d, who, cam, ids, ppm)
valley, ridge, Hs = C.valley_strength(d)
vnorm = np.clip(valley / max(np.percentile(valley[valley > 0], 90), 1e-6), 0, 1)
vn = C.vertex_normals(V, F)
cen = V[F].mean(1)
tv = cKDTree(V)
deltas = np.linspace(-a.reach, a.reach, 41)
G_all, W_all, Q_all, info = [], [], [], []
fa_g = topo.ids[topo.fa[eid]]; fb_g = topo.ids[topo.fb[eid]]
a_face = np.where(L[fa_g] == C.BLACK, fa_g, fb_g); b_face = np.where(L[fa_g] == C.BLACK, fb_g, fa_g)
emid = (topo.V[topo.ev[eid, 0]] + topo.V[topo.ev[eid, 1]]) / 2
vd = np.asarray(cam.f, float); eye = np.asarray(cam.eye, float)
for c in chains:
    Q, t, ln = csmooth.resample(c["P"], c["closed"], 0.02)
    _, j = tv.query(Q); nn = vn[j]
    T = np.gradient(Q, axis=0) if not c["closed"] else np.roll(Q, -1, 0) - np.roll(Q, 1, 0)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-12)
    Wd = np.cross(T, gaussian_filter1d(nn, 3, axis=0)); Wd /= np.maximum(np.linalg.norm(Wd, axis=1, keepdims=True), 1e-12)
    te = cKDTree(Q); dq, jq = te.query(emid, distance_upper_bound=0.1)
    m = np.isfinite(dq)
    if m.sum() < 2:
        continue
    sa = ((cen[a_face[m]] - Q[jq[m]]) * Wd[jq[m]]).sum(1); sb = ((cen[b_face[m]] - Q[jq[m]]) * Wd[jq[m]]).sum(1)
    if np.mean(sa) < np.mean(sb):
        Wd = -Wd                                                   # +W -> black side
    n = len(Q)
    # candidates
    P = Q[:, None, :] + deltas[None, :, None] * Wd[:, None, :]      # (n,41,3)
    pr = cam.project(P.reshape(-1, 3)).reshape(n, len(deltas), 3)
    px, py = pr[..., 0], pr[..., 1]
    s_art = map_coordinates(sdf, [py.ravel(), px.ravel()], order=1, mode="nearest").reshape(px.shape)
    # weight at the curve point (delta 0): image weight, visibility by depth agreement
    qx = np.clip(np.round(px[:, 20]).astype(int), 0, W_ - 1); qy = np.clip(np.round(py[:, 20]).astype(int), 0, H_ - 1)
    fid = ids[qy, qx]
    okf = fid >= 0
    dep_face = np.where(okf, (cen[np.maximum(fid, 0)] - eye) @ vd, np.inf)
    dep_pt = (Q - eye) @ vd
    vis = okf & (np.abs(dep_face - dep_pt) < 0.15)
    inroi = (rois["brow"] | rois["hair"])[qy, qx]
    w = np.where(vis & inroi, wimg[qy, qx], 0.0)
    _, jv = tv.query(P.reshape(-1, 3))
    rel = 1 - vnorm[jv].reshape(n, len(deltas))
    cost = (w[:, None] * np.minimum(np.abs(s_art), 0.6) / 0.1 + (1 - w[:, None]) * a.beta * rel
            + a.gamma * np.abs(deltas)[None, :])
    if a.freeze:
        if w.max() <= 0:
            continue                                               # back hair, ear rims: no art evidence -> untouched
        cost[w <= 0] += 1e3 * (np.abs(deltas)[None, :] > 0.011)
    # pinned ends (open chains): only delta ~ 0 allowed within 0.06 mm of the ends
    if not c["closed"]:
        e = np.minimum(t, ln - t)
        pin = e < 0.06
        cost[pin] += 1e3 * (np.abs(deltas)[None, :] > 0.011)
    # DP (Viterbi) along the curve
    step = np.abs(deltas[:, None] - deltas[None, :]) * a.lam
    acc = cost[0].copy(); back = np.zeros((n, len(deltas)), np.int16)
    for i in range(1, n):
        tot = acc[:, None] + step
        back[i] = tot.argmin(0); acc = tot.min(0) + cost[i]
    path = np.zeros(n, int); path[-1] = int(acc.argmin())
    for i in range(n - 1, 0, -1):
        path[i - 1] = back[i, path[i]]
    dl = deltas[path]
    dl = gaussian_filter1d(dl, a.sigma / 0.02, mode="wrap" if c["closed"] else "nearest")
    if not c["closed"]:
        e = np.minimum(t, ln - t); rmp = np.clip(e / 0.3, 0, 1); rmp = rmp * rmp * (3 - 2 * rmp)
        dl = dl * rmp
    G = Q + dl[:, None] * Wd
    _, jg = tv.query(G); G = G - ((G - V[jg]) * vn[jg]).sum(1)[:, None] * vn[jg]
    G_all.append(G); W_all.append(Wd); Q_all.append(Q)
    info.append(dict(length=round(ln, 2), closed=bool(c["closed"]), art_weight_mean=round(float(w.mean()), 3),
                     moved_mean_mm=round(float(np.abs(dl).mean()), 3), moved_max_mm=round(float(np.abs(dl).max()), 3)))
G = np.concatenate(G_all); Wd = np.concatenate(W_all); Q = np.concatenate(Q_all)
band = a.reach + 0.05
vids = np.unique(F[may])
dq, _ = cKDTree(Q).query(V[vids], distance_upper_bound=band)
inb = vids[np.isfinite(dq)]
_, j = cKDTree(G).query(V[inb])
s = np.full(len(V), np.nan)
s[inb] = ((V[inb] - G[j]) * Wd[j]).sum(1)
corr = may & np.isfinite(s[F]).all(1)
d2, ncut = C.split_by_field(d, s, C.BLACK, C.SKIN, corr)
d2, npr = C.prune_islands(d2, labels=(C.SKIN, C.BLACK), max_mm2=0.5, keep=None)
ar = C.face_areas(V, F)
res = dict(chains=len(info), total_len_mm=round(sum(i["length"] for i in info), 1),
           art_weighted_len_mm=round(sum(i["length"] * i["art_weight_mean"] for i in info), 1),
           moved_mean_mm=round(float(np.mean([i["moved_mean_mm"] for i in info])), 3), cut_faces=ncut, pruned=npr,
           corridor_mm2=round(float(ar[corr].sum()), 2), faces=len(d2["f"]), runtime_s=round(time.time() - t0, 1),
           params=vars(a), per_chain=sorted(info, key=lambda x: -x["length"])[:12])
out = Path(a.out) if a.out else C.X / f"m9_curvenet/{who}.npz"
C.save(out, d2)
json.dump(res, open(out.with_suffix(".json"), "w"), indent=1)
print(who, {k: v for k, v in res.items() if k not in ("per_chain", "params")})

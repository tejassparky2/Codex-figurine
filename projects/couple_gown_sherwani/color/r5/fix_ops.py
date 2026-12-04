"""Couple r5 owner circles (2026-12-04, hero render): box-limited repaints on the 130 mm PART npz, every op in the
whole 150 mm frame (whole = (part - [0,0,DZ]) / S; x across, y depth (front = small y), z up), from ops JSON:
  {"id", "op": "paint", "box": [x0,x1,z0,z1], "y": [y0,y1]?, "from": [labels], "to": label,
        "nx": [lo,hi]? (normal x range), "disk": [cx,cz,r]?, "poly": [[x,z],..]?, "relief": [lo,hi]? (mm above a front depth map blurred by "rsig" mm)}
  {"id", "op": "flood", "box", "seeds": [[x,z],..], "ang": deg, "R": mm, "from", "to", "invert": bool}   (bangles, earring)
  {"id", "op": "restore", "box", "src": parts_dir}   {"id", "op": "front_smooth", "box", "labels": [a,b], "sigma": mm}
  {"id", "op": "smooth", "box", "labels": [a,b], "R": mm, "N": passes}        (majority among those labels)
  {"id", "op": "specks", "box", "labels": [..], "A": mm2}                         (pieces < A mm2 -> neighbour label)
protect faces are never changed by smooth / specks unless "force": true. Extra masks: "ny", "not_disk": [cx,cz,rx,rz],
  "cyl": fit.npy + "t": [t0,t1] + "r": [r0,r1] (bangle_fit.py). usage: fix_ops.py parts_in parts_out ops.json"""
import json, sys, numpy as np
from pathlib import Path
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import geo
S = 130 / 150; DZ = -0.8667
pin, pout = Path(sys.argv[1]), Path(sys.argv[2]); pout.mkdir(exist_ok=True)
OPS = json.load(open(sys.argv[3]))
for name in ("bride", "groom"):
    if name not in OPS: continue
    z = dict(np.load(pin / (name + ".npz"))); v = (z["v"].astype(float) - [0, 0, DZ]) / S; f = z["f"].astype(np.int64)
    L = z["l"].astype(np.int64).copy(); prot = z["protect"].astype(bool); c = v[f].mean(1); N, A = geo.normals(v, f)
    Ap = A * S * S
    for o in OPS.get(name, []):
        x0, x1, z0, z1 = o["box"]; m = (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
        if "y" in o: m &= (c[:, 1] > o["y"][0]) & (c[:, 1] < o["y"][1])
        if "ny" in o: m &= (N[:, 1] > o["ny"][0]) & (N[:, 1] < o["ny"][1])
        if "not_disk" in o: m &= ((c[:, 0] - o["not_disk"][0]) / o["not_disk"][2]) ** 2 + ((c[:, 2] - o["not_disk"][1]) / o["not_disk"][3]) ** 2 > 1
        if "cyl" in o:      # bangles: radius from a fitted wrist axis (bangle_fit.py) and position along it
            q = np.load(o["cyl"]); a, d = q[:3], q[3:6]; w = c - a; t = w @ d; r = np.linalg.norm(w - np.outer(t, d), axis=1)
            m &= (t > o["t"][0]) & (t < o["t"][1]) & (r > o["r"][0]) & (r < o["r"][1])
        if "poly" in o:     # front-view polygon [[x,z],...]
            from matplotlib.path import Path as MPath
            m &= MPath(np.array(o["poly"])).contains_points(c[:, [0, 2]])
        if "disk" in o: m &= np.hypot(c[:, 0] - o["disk"][0], c[:, 2] - o["disk"][1]) < o["disk"][2]
        before = L.copy()
        if not o.get("force") and o["op"] == "paint" and o.get("keep_protect"): m &= ~prot
        if o["op"] == "restore":    # labels back from an earlier round (same mesh) inside the masks
            src_l = np.load(o["src"] + "/" + name + ".npz")["l"].astype(np.int64); L[m] = src_l[m]
        elif o["op"] == "front_smooth":   # two-colour boundary smoothed in the FRONT view, visible faces only
            a_, b_ = o["labels"]; K = o.get("K", 40.0); pad = 1.0; sg = o.get("sigma", 0.3)
            bb = (c[:, 0] > x0 - pad) & (c[:, 0] < x1 + pad) & (c[:, 2] > z0 - pad) & (c[:, 2] < z1 + pad) & (N[:, 1] < 0)
            idx = np.flatnonzero(bb); W = int((x1 - x0 + 2 * pad) * K); H = int((z1 - z0 + 2 * pad) * K)
            ix = ((c[idx, 0] - x0 + pad) * K).astype(int).clip(0, W - 1); iz = ((z1 + pad - c[idx, 2]) * K).astype(int).clip(0, H - 1)
            o_ = np.argsort(-c[idx, 1]); Im = np.full((H, W), -1); Im[iz[o_], ix[o_]] = idx[o_]
            j = ndi.distance_transform_edt(Im < 0, return_distances=False, return_indices=True); Im = Im[j[0], j[1]]
            Lim = L[Im]; Dm = c[Im, 1]; inab = np.isin(Lim, [a_, b_])
            num = ndi.gaussian_filter(((Lim == b_) & inab).astype(float), sg * K); den = ndi.gaussian_filter(inab.astype(float), sg * K)
            nb_ = num / np.maximum(den, 1e-6) > 0.5
            jx = ((c[:, 0] - x0 + pad) * K).astype(int).clip(0, W - 1); jz = ((z1 + pad - c[:, 2]) * K).astype(int).clip(0, H - 1)
            vis = m & (N[:, 1] < 0) & (np.abs(Dm[jz, jx] - c[:, 1]) < o.get("front", 0.25)) & np.isin(L, [a_, b_]) & (~prot | bool(o.get("force")))
            L[vis] = np.where(nb_[jz[vis], jx[vis]], b_, a_)
        elif o["op"] == "flood":      # crease-bounded flood from seeds (front-most face at x,z), non-cap faces in a sphere R
            cap = z["cap"].astype(bool); sd = []
            for sx, sz in o["seeds"]:
                col = np.flatnonzero((np.abs(c[:, 0] - sx) < 0.15) & (np.abs(c[:, 2] - sz) < 0.15)); sd.append(col[np.argmin(c[col, 1])])
            cen = c[sd].mean(0); sel = np.flatnonzero((np.linalg.norm(c - cen, axis=1) < o.get("R", 7)) & ~cap)
            fa, fb = geo.adjacency(f[sel]); ok = (N[sel][fa] * N[sel][fb]).sum(1) > np.cos(np.radians(o.get("ang", 25)))
            n_, cc_ = connected_components(coo_matrix((np.ones(int(ok.sum())), (fa[ok], fb[ok])), shape=(len(sel), len(sel))), directed=False)
            pos = np.full(len(f), -1); pos[sel] = np.arange(len(sel))
            reg = np.zeros(len(f), bool); reg[sel[np.isin(cc_, np.unique(cc_[pos[sd]]))]] = True
            print("   flood region %d faces, %.2f mm2 at print" % (reg.sum(), Ap[reg].sum()))
            m &= (~reg if o.get("invert") else reg) & np.isin(L, o["from"]); L[m] = o["to"]
        elif o["op"] == "paint":
            m &= np.isin(L, o["from"])
            if "nx" in o: m &= (N[:, 0] > o["nx"][0]) & (N[:, 0] < o["nx"][1])
            if "relief" in o:
                K = 20.0; pad = 3.0; W = int((x1 - x0 + 2 * pad) * K); H = int((z1 - z0 + 2 * pad) * K)
                bb = (c[:, 0] > x0 - pad) & (c[:, 0] < x1 + pad) & (c[:, 2] > z0 - pad) & (c[:, 2] < z1 + pad) & (N[:, 1] < 0)
                ix = ((c[bb, 0] - x0 + pad) * K).astype(int).clip(0, W - 1); iz = ((z1 + pad - c[bb, 2]) * K).astype(int).clip(0, H - 1)
                D = np.full((H, W), np.inf); np.minimum.at(D, (iz, ix), c[bb, 1])
                bad = ~np.isfinite(D); j = ndi.distance_transform_edt(bad, return_distances=False, return_indices=True); D = D[j[0], j[1]]
                Db = ndi.gaussian_filter(D, o.get("rsig", 0.8) * K)
                jx = ((c[:, 0] - x0 + pad) * K).astype(int).clip(0, W - 1); jz = ((z1 + pad - c[:, 2]) * K).astype(int).clip(0, H - 1)
                rel = Db[jz, jx] - c[:, 1]; front = np.abs(D[jz, jx] - c[:, 1]) < o.get("front", 0.3)
                if "close" in o:    # necklace: relief threshold on the depth image, closed, small pieces dropped
                    Ri = Db - D; Mi = (Ri > o["relief"][0]) & (Ri < o["relief"][1]); cr = o["close"] * K
                    Mi = ndi.distance_transform_edt(~(ndi.distance_transform_edt(~Mi) <= cr)) > cr if cr > 0 else Mi
                    lab_, n_ = ndi.label(Mi); sz = np.bincount(lab_.ravel()); keep_ = sz >= o.get("min_mm2", 1.0) * K * K; keep_[0] = False
                    Mi = keep_[lab_]
                    m &= Mi[jz, jx] & front
                else:
                    m &= (rel > o["relief"][0]) & (rel < o["relief"][1]) & front & (N[:, 1] < 0)
            L[m] = o["to"]
        elif o["op"] == "smooth":   # majority within ~R: label indicators diffused over the face adjacency (sparse;
            # the radius-ball neighbour lists took 9 GB on the groom at R 0.6), steps = (R / spacing)^2
            from scipy.sparse import diags
            sel = np.flatnonzero(m & np.isin(L, o["labels"]) & (~prot | bool(o.get("force"))))
            if len(sel) < 3: continue
            fa, fb = geo.adjacency(f[sel]); ns = len(sel)
            G = coo_matrix((np.ones(2 * len(fa) + ns), (np.r_[fa, fb, np.arange(ns)], np.r_[fb, fa, np.arange(ns)])), shape=(ns, ns)).tocsr()
            G = diags(1.0 / np.asarray(G.sum(1)).ravel()) @ G
            e = np.median(np.linalg.norm(c[sel][fa] - c[sel][fb], axis=1)); steps = int(min(3000, max(1, (o["R"] / max(e, 1e-4)) ** 2)))
            labs = np.array(o["labels"])
            for _ in range(o.get("N", 2)):
                F_ = (L[sel][:, None] == labs[None, :]).astype(np.float32)
                for _s in range(steps): F_ = G @ F_
                L[sel] = labs[F_.argmax(1)]
        elif o["op"] == "specks":
            sel = np.flatnonzero(m & (~prot | bool(o.get("force")))); fa, fb = geo.adjacency(f[sel]); Asel = Ap[sel]
            for _ in range(4):
                l = L[sel]; same = l[fa] == l[fb]
                n, cc = connected_components(coo_matrix((np.ones(int(same.sum())), (fa[same], fb[same])),
                                                        shape=(len(sel), len(sel))), directed=False)
                ar = np.bincount(cc, weights=Asel, minlength=n); lab_of = np.zeros(n, np.int64); lab_of[cc] = l
                small = (ar < o["A"]) & np.isin(lab_of, o["labels"])
                d = ~same; pa = np.concatenate([cc[fa[d]], cc[fb[d]]]); nl = np.concatenate([l[fb[d]], l[fa[d]]])
                k = small[pa]
                if not k.any(): break
                key = pa[k] * 16 + nl[k]; u, cn = np.unique(key, return_counts=True)
                best = np.full(n, -1); bc = np.zeros(n)
                for k_, c_ in zip(u, cn):        # each small piece takes the label it shares most edges with
                    p_, lb_ = divmod(int(k_), 16)
                    if c_ > bc[p_]: bc[p_] = c_; best[p_] = lb_
                go = best[cc] >= 0
                if not go.any(): break
                l = l.copy(); l[go] = best[cc][go]; L[sel] = l
        elif o["op"] in ("cyl_mirror", "cyl_smooth"):   # head-cylinder map (cylmap.py): sides of the face, where
            # front cameras smear. theta deg (0 = face front, + = person's left), h mm along the head 'up'; per pixel the
            # outermost face; only faces within "tol" mm of it change. cyl_mirror: copy the label at (-theta, h).
            fr = json.load(open("r4/frames.json"))[o.get("frame", name)]; ctr = np.array(fr["origin"]) - o.get("D", 12.0) * np.array(fr["normal"])
            P = c - ctr; X = P @ np.array(fr["right"]); Y = P @ np.array(fr["normal"]); Hh = P @ np.array(fr["up"])
            rad = np.hypot(X, Y); th = np.degrees(np.arctan2(X, Y)); PPD, PPM = 3.0, 8.0; TH = 180.0; H1 = 30.0
            near = m & (rad < 26) & (Hh > -40) & (Hh < H1)
            Wd = int(2 * TH * PPD); Hd = int((H1 + 40) * PPM)
            ix = ((th + TH) * PPD).astype(int).clip(0, Wd - 1); iy = ((H1 - Hh) * PPM).astype(int).clip(0, Hd - 1)
            idx = np.flatnonzero(near); key = iy[idx] * Wd + ix[idx]; od = np.lexsort((rad[idx], key)); kk = key[od]
            last = np.r_[kk[1:] != kk[:-1], True]; Im = np.full(Hd * Wd, -1, np.int64); Im[kk[last]] = idx[od][last]
            Im = Im.reshape(Hd, Wd); dd, (jr, jc) = ndi.distance_transform_edt(Im < 0, return_indices=True); Im = np.where(dd <= 3, Im[jr, jc], -1)
            Lim = np.where(Im >= 0, L[np.maximum(Im, 0)], -1); Rim = np.where(Im >= 0, rad[np.maximum(Im, 0)], 0)
            t0, t1 = o["th"]; h0, h1 = o["h"]
            win = (th > t0) & (th < t1) & (Hh > h0) & (Hh < h1) & near & (rad > Rim[iy, ix] - o.get("tol", 0.8))
            for ex in o.get("exclude", []):
                win &= ~((th > ex[0]) & (th < ex[1]) & (Hh > ex[2]) & (Hh < ex[3]))
            labs = o.get("labels", [0, 1]); win &= np.isin(L, labs) & (~prot | bool(o.get("force")))
            if o["op"] == "cyl_mirror":
                mx = ((-th + TH) * PPD).astype(int).clip(0, Wd - 1); tgt = Lim[iy, mx]
                ok = win & np.isin(tgt, labs); L[ok] = tgt[ok]
            else:
                a_, b_ = labs; sg = o.get("sigma", 0.4); pxmm = PPD * 180 / (np.pi * o.get("R", 14.0))
                Lim = np.where(Im >= 0, L[np.maximum(Im, 0)], -1); inab = np.isin(Lim, [a_, b_])
                num = ndi.gaussian_filter(((Lim == b_) & inab).astype(float), (sg * PPM, sg * pxmm))
                den = ndi.gaussian_filter(inab.astype(float), (sg * PPM, sg * pxmm))
                nb_ = num / np.maximum(den, 1e-6) > 0.5; L[win] = np.where(nb_[iy[win], ix[win]], b_, a_)
        ch = int((L != before).sum())
        print("%s %-18s %-6s changed %6d faces (%.2f mm2 at print)" % (name, o["id"], o["op"], ch, Ap[L != before].sum()))
    z["l"] = L.astype(z["l"].dtype); np.savez(pout / (name + ".npz"), **z)

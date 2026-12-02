"""Trace each brow from the sculpt: the raised plateau above the eye. Frame per brow = the eye frame moved up.
relief = height above a smooth base surface interpolated from the skin round the brow.
out: maps/brow_<eye>.npz (mask B, Hm, frame), base/brow_trace.jpg"""
import json, sys, numpy as np, cv2
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import geo, eyemap as EM
PPM = 40; HALF = 9.0; UP = 5.0


def frame_of(e):
    c = np.array(e["c"]) + UP * np.array(e["u"])
    return c, np.array(e["r"]), np.array(e["u"]), np.array(e["n"])


if __name__ == "__main__":
    z = np.load(sys.argv[1] if len(sys.argv) > 1 else "out/s1.npz")
    V, F, L, par, keep = z["v"], z["f"].astype(np.int64), z["l"], z["parent"], z["frm"]
    per = geo.person_of(par)
    vper = np.zeros(len(V), np.int8); vper[F.ravel()] = np.repeat(per, 3)
    vkeep = np.zeros(len(V), bool); vkeep[F[keep].ravel()] = True
    frm = z["frm0"]; vfrm = np.zeros(len(V), bool); vfrm[F[frm].ravel()] = True
    vblack = np.zeros(len(V), bool); vblack[F[(L == geo.BLACK) & ~keep].ravel()] = True
    fr = json.load(open("eye_frames.json")); tree = cKDTree(V); tiles = []
    def membrane(Hm, M):
        """harmonic fill of Hm inside mask M (Dirichlet from the surround)."""
        from scipy.sparse import coo_matrix
        from scipy.sparse.linalg import spsolve
        ds = 2; h = Hm[::ds, ::ds]; m = M[::ds, ::ds].copy(); m[0] = m[-1] = False; m[:, 0] = m[:, -1] = False
        idx = -np.ones(h.shape, int); n = int(m.sum()); idx[m] = np.arange(n)
        ys, xs = np.nonzero(m); rows = []; cols = []; vals = []; rhs = np.zeros(n)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            j = idx[ys + dy, xs + dx]; inside = j >= 0
            rows.append(np.arange(n)[inside]); cols.append(j[inside]); vals.append(-np.ones(inside.sum()))
            rhs[~inside] += h[ys + dy, xs + dx][~inside]
        rows.append(np.arange(n)); cols.append(np.arange(n)); vals.append(4 * np.ones(n))
        A = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n)).tocsr()
        out = h.copy(); out[m] = spsolve(A, rhs)
        return cv2.resize(out.astype(np.float32), Hm.shape[::-1], interpolation=cv2.INTER_LINEAR)

    data = {}
    for nm, _ in geo.EYES:
        e = fr[nm]; p = geo.NAMES.index(nm.split("_")[0]); c, r_, u_, n_ = frame_of(e)
        idx = np.array(tree.query_ball_point(c, 15.0)); idx = idx[(vper[idx] == p) & ~(vfrm[idx] if nm.startswith('mom') else vkeep[idx])]
        Hm, src = EM.hmap(V[idx], c, r_, u_, n_, HALF, PPM)
        Hm = cv2.GaussianBlur(Hm, (0, 0), 1.0)
        ia_ = np.array(tree.query_ball_point(c, 15.0)); ia_ = ia_[(vper[ia_] == p) & ~vfrm[ia_]]
        Hall = cv2.GaussianBlur(EM.hmap(V[ia_], c, r_, u_, n_, HALF, PPM)[0], (0, 0), 1.0)
        W = Hm.shape[0]
        blk = vblack[idx][np.maximum(src, 0)] & (src >= 0)
        yy, xx = np.mgrid[0:W, 0:W]; a = xx / PPM - HALF; b = HALF - yy / PPM
        seed = ndi.binary_opening(blk & (b > -2.6) & (b < 6.5), iterations=3)
        lb, k = ndi.label(seed); best = None
        for i in range(1, k + 1):
            cy, cx = ndi.center_of_mass(lb == i); sz = (lb == i).sum()
            if HALF - cy / PPM > -1.0 and (best is None or sz > best[0]): best = (sz, i)
        seed = (lb == best[1]) if best else np.zeros_like(seed)
        data[nm] = dict(Hm=Hm, Hall=Hall, seed=seed, khair=(vkeep[idx] & ~vfrm[idx])[np.maximum(src, 0)])
    from skimage.segmentation import watershed

    def crease(Hm):
        sm = cv2.GaussianBlur(Hm, (0, 0), 0.05 * PPM); lap = cv2.Laplacian(sm, cv2.CV_64F, ksize=3) * PPM * PPM / 4
        return cv2.GaussianBlur(np.clip(lap, 0, 8), (0, 0), 2.0)

    def trace(Hm, seed):
        M = ndi.binary_dilation(seed, iterations=int(1.0 * PPM)); pl = 0
        for it in range(2):
            base = membrane(Hm, M); rel = Hm - base
            core = ndi.binary_erosion(seed, iterations=6)
            pl = np.percentile(rel[core], 70) if core.sum() > 50 else 0.3
            cand = ndi.binary_closing((rel > max(0.07, 0.3 * pl)) & M, iterations=3)
            lb, k = ndi.label(cand); ov = ndi.sum(seed, lb, range(1, k + 1))
            B = ndi.binary_fill_holes(lb == (1 + np.argmax(ov)))
            M = ndi.binary_dilation(B, iterations=int(0.8 * PPM))
        th = ndi.distance_transform_edt(B).max() / PPM
        mk = np.zeros(B.shape, np.int32)
        mk[~ndi.binary_dilation(B, iterations=int(0.8 * PPM))] = 1
        mk[ndi.binary_erosion(B, iterations=int(min(0.55, 0.6 * th) * PPM))] = 2
        B = watershed(crease(Hm), mk) == 2
        B = ndi.binary_opening(B, iterations=int(0.12 * PPM))
        lb, k = ndi.label(B); B = lb == (1 + np.argmax(ndi.sum(B, lb, range(1, k + 1))))
        return ndi.gaussian_filter(B.astype(np.float32), 0.10 * PPM) > 0.5, pl, rel

    def edge_score(Hm, B):
        e = B ^ ndi.binary_erosion(B); return float(crease(Hm)[e].mean())

    def align(Bo, Fl):
        """integer shift of Fl that best overlaps Bo"""
        c1 = np.array(ndi.center_of_mass(Bo)); c2 = np.array(ndi.center_of_mass(Fl)); best = (-1, None)
        for dy in range(-16, 17, 4):
            for dx in range(-16, 17, 4):
                S = ndi.shift(Fl.astype(np.float32), c1 - c2 + (dy, dx), order=0) > 0.5
                iou = (S & Bo).sum() / max((S | Bo).sum(), 1)
                if iou > best[0]: best = (iou, S)
        return best

    final = {}; info = {}
    for nm, _ in geo.EYES:
        final[nm], pl, rel = trace(data[nm]["Hm"], data[nm]["seed"]) if data[nm]["seed"].sum() > 200 else (np.zeros_like(data[nm]["seed"]), 0, None)
        info[nm] = dict(pl=pl, rel=rel)
    order = [n for n, _ in geo.EYES]
    for i in range(0, 12, 2):
        a_, b_ = geo.EYES[i][0], geo.EYES[i + 1][0]
        for rnd in range(1):
            sa = edge_score(data[a_]["Hm"], final[a_]) if final[a_].any() else -1
            sb = edge_score(data[b_]["Hm"], final[b_]) if final[b_].any() else -1
            good, bad = (a_, b_) if sa >= sb else (b_, a_)
            iou, S = align(final[bad], final[good][:, ::-1]) if final[bad].any() else (0, final[good][:, ::-1])
            print(f"  {a_[:-2]} pair IoU {iou:.2f} edge scores {sa:.2f} {sb:.2f}")
            if iou >= 0.6: break
            # redo the weaker one from the mirrored good one: best shift = strongest crease under its outline
            Fl = final[good][:, ::-1]; cr = crease(data[bad]["Hm"]); best = (-1, None)
            for dy in range(-40, 41, 4):
                for dx in range(-40, 41, 4):
                    S = ndi.shift(Fl.astype(np.float32), (dy, dx), order=0) > 0.5
                    e = S ^ ndi.binary_erosion(S); sc = cr[e].mean()
                    if sc > best[0]: best = (sc, S)
            final[bad], pl, rel = trace(data[bad]["Hm"], best[1]); info[bad] = dict(pl=pl, rel=rel)
        # drop anything one brow has that the mirrored other has not within 0.5 mm (tracing leaks)
        for x in (a_, b_): print('   pre-clip', x, np.ptp(np.nonzero(final[x])[1]) / PPM, (ndi.binary_dilation(final[x], iterations=20) & data[x]['khair']).sum(), data[x]['khair'].sum())
        hairy = a_.startswith('mom') and any((ndi.binary_dilation(final[x], iterations=20) & data[x]["khair"]).sum() > 200 for x in (a_, b_))
        for x, y in ((a_, b_), (b_, a_)):
            iou, S = align(final[x], final[y][:, ::-1])
            if hairy: S = np.ones_like(S)
            B = final[x] & ndi.binary_dilation(S | data[y]["khair"][:, ::-1], iterations=int(0.3 * PPM))
            B = ndi.binary_opening(B, iterations=int(0.12 * PPM))
            lb, k = ndi.label(B); B = lb == (1 + np.argmax(ndi.sum(B, lb, range(1, k + 1))))
            info[x]["B"] = ndi.gaussian_filter(B.astype(np.float32), 0.10 * PPM) > 0.5
        for x, y in ((a_, b_), (b_, a_)):
            final[x] = info[x]["B"]
        iou, S = align(final[a_], final[b_][:, ::-1])
        d1 = ndi.distance_transform_edt(~S)[final[a_]].max() / PPM; d2 = ndi.distance_transform_edt(~final[a_])[S].max() / PPM
        print(f"  {a_[:-2]} final IoU {iou:.2f}, largest left/right outline difference {max(d1, d2):.2f} mm")
    for nm in order:
        B = final[nm]; Hm = data[nm]["Hm"]; seed = data[nm]["seed"]; pl = info[nm]["pl"]; rel = info[nm]["rel"]
        if rel is None: rel = np.zeros_like(Hm)
        ys, xs = np.nonzero(B)
        thick = 2 * ndi.distance_transform_edt(B).max() / PPM
        print(f"{nm:10s} brow length {(xs.max() - xs.min()) / PPM:.2f} mm, max thickness {thick:.2f} mm, area {B.sum() / PPM ** 2:.1f} mm2, "
              f"plateau {pl:.2f} mm, old black area {seed.sum() / PPM ** 2:.1f}")
        np.savez(f"maps/brow_{nm}.npz", B=B, Hall=data[nm]["Hall"].astype(np.float32), Hm=Hm.astype(np.float32), seed=seed, rel=rel.astype(np.float32), khair=data[nm]["khair"])
        sm = cv2.GaussianBlur(Hm, (0, 0), 0.05 * PPM); lap = cv2.Laplacian(sm, cv2.CV_64F, ksize=3) * PPM * PPM / 4
        t = cv2.cvtColor(np.clip(128 + lap * 40, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        t2 = cv2.cvtColor(np.clip(128 + rel * 250, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        for img in (t, t2):
            cn, _ = cv2.findContours(seed.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(img, cn, -1, (255, 120, 0), 1)
            cn, _ = cv2.findContours(B.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(img, cn, -1, (0, 0, 255), 1)
        t = np.concatenate([t, t2], 1)[60:480]
        cv2.putText(t, nm, (5, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2); tiles.append(t)
    import rt
    tiles = [tiles[order.index(n)] for n, _ in geo.EYES]
    cv2.imwrite("base/brow_trace.jpg", rt.grid(tiles, 2), [cv2.IMWRITE_JPEG_QUALITY, 92])

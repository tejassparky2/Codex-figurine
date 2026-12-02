"""Apply the SAM 2.1 multi-view votes (sam_lift.py) to the model: frames and teeth become exactly the object SAM sees
from 15 angles (walls, undersides and tooth edges included).
  object   seen in >= MIN_SEEN views and inside SAM's mask in >= ON of them   -> object colour
  not      the object's colour but inside the mask in <= OFF of the views       -> the colour around it (edge vote)
Eyes (the Pixar drawing) and brows are never touched; smile lines stay.
usage: python apply_sam.py in.npz out.npz
"""
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
sys.path.insert(0, str(H))
import meshops  # noqa: E402
from sam_lift import TARGETS, EYES  # noqa: E402
import face_design as FD  # noqa: E402

ON, OFF, MIN_SEEN = 0.6, 0.2, 3
NAMES = ["grandpa", "grandma", "dad", "girl", "mom", "boy"]

if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    z = np.load(src)
    V, F = np.asarray(z["v"], float), np.asarray(z["f"], np.int64)
    L = np.asarray(z["l"]).astype(int); par = np.asarray(z["parent"])
    person = np.load(H / "person.npy").astype(int)[par]
    _, area = meshops.face_normals_areas(V, F)
    c = V[F].mean(1)
    eye = np.zeros(len(F), bool); brow = np.zeros(len(F), bool)
    for _n, (ex, ez), (hx, hz) in EYES:
        eye |= (np.abs(c[:, 0] - ex) < hx + 0.3) & (np.abs(c[:, 2] - ez) < hz + 0.3)
        brow |= (np.abs(c[:, 0] - ex) < hx + 1.5) & (c[:, 2] > ez + hz - 0.3) & (c[:, 2] < ez + hz + 6.0)
    fa = fb = None
    D = np.load(H / "views" / "face_cls.npy")
    for name, (p, (x0, x1, z0, z1), col, _fbox) in TARGETS.items():
        _box = (x0, x1, z0, z1)
        f = H / "views" / f"sam_{name}.npz"
        if not f.exists():
            continue
        s = np.load(f); idx, vt, sn = s["idx"], s["votes"], s["seen"]
        ok = (sn >= MIN_SEEN) & (person[idx] == p) & ~eye[idx]
        if name.startswith("frame"):
            ok &= ~brow[idx]
        r = vt / np.maximum(sn, 1)
        on = idx[ok & (r >= ON)]
        off = idx[ok & (r <= OFF) & (L[idx] == col)]
        if name.startswith("frame"):                   # SAM's front masks include the lenses: add frame colour only
            fm = ndi.binary_dilation(D == col, iterations=int(0.6 * FD.PPM))     # at the frame outline (rim walls)
            cc_ = ((c[on, 0] - FD.FX0) * FD.PPM).astype(int); rr_ = ((FD.FZ1 - c[on, 2]) * FD.PPM).astype(int)
            okp = (cc_ >= 0) & (cc_ < D.shape[1]) & (rr_ >= 0) & (rr_ < D.shape[0])
            keep = np.zeros(len(on), bool); keep[okp] = fm[rr_[okp], cc_[okp]]
            on = on[keep]
        if name.startswith("teeth"):                   # teeth stay inside the mouth; smile lines and lips untouched
            on = on[L[on] != 1]
            # one smooth outline: SAM's tooth faces splatted in the front grid, gaps closed, drips trimmed
            x0_, x1_, z0_, z1_ = _box
            r0_, r1_, c0_, c1_ = FD.px(x0_, x1_, z0_, z1_)
            M = np.zeros((r1_ - r0_, c1_ - c0_), bool)
            cc_ = ((c[on, 0] - FD.FX0) * FD.PPM).astype(int) - c0_; rr_ = ((FD.FZ1 - c[on, 2]) * FD.PPM).astype(int) - r0_
            okp = (cc_ >= 0) & (cc_ < M.shape[1]) & (rr_ >= 0) & (rr_ < M.shape[0])
            M[rr_[okp], cc_[okp]] = True
            M = ndi.binary_closing(ndi.binary_dilation(M, iterations=3), iterations=int(0.25 * FD.PPM))
            M = ndi.binary_fill_holes(M)
            M = ndi.binary_opening(M, iterations=int(0.2 * FD.PPM))
            M = ndi.gaussian_filter(M.astype(np.float32), 0.08 * FD.PPM) > 0.5
            # one crescent with the corners pinned (cap-bust recipe): smooth top and bottom curves through SAM's outline
            colsM = np.flatnonzero(M.any(0))
            if len(colsM) > 20:
                xs_ = colsM; topr = np.array([np.flatnonzero(M[:, k]).min() for k in xs_]); botr = np.array([np.flatnonzero(M[:, k]).max() for k in xs_])
                cl_, cr_ = xs_.min(), xs_.max()
                mid_l = (topr[0] + botr[0]) / 2; mid_r = (topr[-1] + botr[-1]) / 2
                xt = np.r_[cl_, xs_, cr_]; w_ = np.r_[50, np.ones(len(xs_)), 50]
                cu = np.polyfit(xt, np.r_[mid_l, topr, mid_r], 4, w=w_); cb = np.polyfit(xt, np.r_[mid_l, botr, mid_r], 4, w=w_)
                RR, CC = np.mgrid[0:M.shape[0], 0:M.shape[1]]
                M = (CC > cl_) & (CC < cr_) & (RR > np.polyval(cu, CC)) & (RR < np.polyval(cb, CC))
            mb = np.flatnonzero((person == p) & (c[:, 0] > x0_) & (c[:, 0] < x1_) & (c[:, 2] > z0_) & (c[:, 2] < z1_)
                                & np.isin(L, [0, 2]))
            cb = ((c[mb, 0] - FD.FX0) * FD.PPM).astype(int) - c0_; rb = ((FD.FZ1 - c[mb, 2]) * FD.PPM).astype(int) - r0_
            okb = (cb >= 0) & (cb < M.shape[1]) & (rb >= 0) & (rb < M.shape[0])
            inM = np.zeros(len(mb), bool); inM[okb] = M[rb[okb], cb[okb]]
            seenm = np.zeros(len(F), bool); seenm[idx[sn >= MIN_SEEN]] = True
            sel_on = mb[inM & seenm[mb]]; sel_off = mb[~inM & (L[mb] == 2)]
            L[sel_off] = 0
            on = sel_on
        add = on[L[on] != col]
        L[add] = col
        # 'off' faces take the colour of their non-object neighbours
        if len(off):
            if fa is None:
                fa, fb, ev = meshops.face_adjacency(F, len(V))
            m = np.zeros(len(F), bool); m[off] = True
            for _ in range(30):
                d = (m[fa] & ~m[fb]) | (m[fb] & ~m[fa])
                if not d.any():
                    break
                a_ = np.where(m[fa[d]], fa[d], fb[d]); b_ = np.where(m[fa[d]], fb[d], fa[d])
                good = L[b_] != col
                vts = coo_matrix((np.ones(good.sum()), (a_[good], L[b_][good])), shape=(len(F), 10)).tocsr()
                has = np.asarray(vts.sum(1)).ravel() > 0
                newl = np.asarray(vts.argmax(1)).ravel()
                fill = m & has
                L[fill] = newl[fill]; m &= ~fill
        print(f"{name}: SAM object -> {NAMES[p]} {'frame' if name.startswith('frame') else 'teeth'}: "
              f"+{area[add].sum():.1f} mm2 added, {area[off].sum():.1f} mm2 released")
    np.savez(dst, v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=par)
    print("wrote", dst)

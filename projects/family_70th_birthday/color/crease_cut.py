"""Experiment E1 (family 70th): a 3D crease-aware graph cut on the FINISHED model.

Every decision so far was made in a 2-D front view and patched in 3D; walls, undersides and curls that the front camera
does not see kept texture colours.  Here the labels are regularised on the mesh itself (alpha-expansion, PyMaxflow):
  data      lambda * area * [label != current]          (the current colouring is the evidence)
            infinite for colours the person does not own, and for LOCKED faces (eye drawing, glasses frames,
            teeth + smile lines, grandpa's buttons) for any change
  boundary  mu * edge_length * g(edge)                   (Potts)
            g = exp(-theta/T_CONCAVE) on concave creases (valleys: base of brows, locks, moustache, collars),
                exp(-theta/T_CONVEX)  on convex edges, 1 on smooth surface
So a speck smaller than ~2*mu/lambda mm across disappears, and a boundary within ~mu/lambda mm of a sculpted crease moves
onto it - in 3D, on every side of the model.
usage: python crease_cut.py in.npz out.npz [--mu-lambda 0.5]
"""
import sys
import time
from pathlib import Path

import maxflow
import numpy as np

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
sys.path.insert(0, str(H))
import meshops  # noqa: E402
import eyes_pixar as EP  # noqa: E402
import mouth_geo as MG  # noqa: E402
from face_geo import WIN, NAMES  # noqa: E402
from thin_lock import BOX  # noqa: E402

OWN = {0: [0, 1, 2, 3, 4], 1: [0, 1, 2, 4, 6, 7], 2: [0, 1, 2, 8], 3: [0, 1, 2, 5, 9], 4: [0, 1, 2, 5, 6],
       5: [0, 1, 2, 3, 8]}
ALLOW = np.zeros((6, 10), bool)
for p_, cs_ in OWN.items():
    ALLOW[p_, cs_] = True
T_CONCAVE, T_CONVEX = np.deg2rad(12.0), np.deg2rad(30.0)
BIG = 1e9


def main():
    args = sys.argv[1:]
    ml = 0.5
    if "--mu-lambda" in args:
        i = args.index("--mu-lambda"); ml = float(args[i + 1]); args = args[:i] + args[i + 2:]
    src, dst = args[0], args[1]
    t0 = time.time()
    z = np.load(src)
    V, F = np.asarray(z["v"], float), np.asarray(z["f"], np.int64)
    L = np.asarray(z["l"]).astype(int); par = np.asarray(z["parent"])
    person = np.load(H / "person.npy").astype(int)[par]
    nrm, area = meshops.face_normals_areas(V, F)
    c = V[F].mean(1)
    # region: the face/collar windows (+1 mm)
    reg = np.zeros(len(F), bool)
    for p, (x0, x1, z0, z1) in WIN.items():
        reg |= (person == p) & (c[:, 0] > x0 - 1) & (c[:, 0] < x1 + 1) & (c[:, 2] > z0 - 1) & (c[:, 2] < z1 + 1)
    # locked faces
    lock = np.zeros(len(F), bool)
    eyec = np.zeros(len(F), bool)
    for _nm, (ex, ez), (hx, hz), _ in EP.EYES:
        eyec |= (np.abs(c[:, 0] - ex) < hx + 0.3) & (np.abs(c[:, 2] - ez) < hz + 0.3) & (nrm[:, 1] < -0.2)
    fa0, fb0, _ = meshops.face_adjacency(F, len(V))
    from scipy.sparse import coo_matrix as _coo
    from scipy.sparse.csgraph import connected_components as _cc
    import face_design as FDv
    from embreex import rtcore_scene as _rtcs
    from embreex.mesh_construction import TriangleMesh as _TM
    _sc = _rtcs.EmbreeScene(); _TM(_sc, V[F].astype(np.float32))
    _Dv = np.load(H / "views" / "face_cls.npy")
    ce_ = np.flatnonzero(eyec)                       # the eye drawing is what the front camera sees: the cheek behind
    org_ = np.stack([c[ce_, 0], np.full(len(ce_), -300.0), c[ce_, 2]], 1).astype(np.float32)   # a rim is not locked
    yh_ = -300.0 + _sc.run(org_, np.tile(np.array([0, 1, 0], np.float32), (len(ce_), 1)), output=1)["tfar"]
    ev_ = np.abs(c[ce_, 1] - yh_) < 0.15
    lock[ce_[ev_]] = True
    print(f"eye lock: {ev_.sum():,} visible faces, {(~ev_).sum():,} hidden ones left free", flush=True)
    fvis = np.zeros(len(F), bool)                    # frame faces hit first by front rays on the designed frame
    for p_, ((gx0, gx1, gz0, gz1), fc_) in FDv.GLASSES.items():
        r0_, r1_, c0_, c1_ = FDv.px(gx0 - 3, gx1 + 3, gz0, gz1)
        rr_, cq_ = np.mgrid[r0_:r1_, c0_:c1_]; rr_, cq_ = rr_.ravel(), cq_.ravel()
        k_ = _Dv[rr_, cq_] == fc_
        X_ = FDv.FX0 + (cq_[k_] + 0.5) / FDv.PPM; Z_ = FDv.FZ1 - (rr_[k_] + 0.5) / FDv.PPM
        org_ = np.stack([X_, np.full(X_.size, -300.0), Z_], 1).astype(np.float32)
        pid_ = _sc.run(org_, np.tile(np.array([0, 1, 0], np.float32), (len(org_), 1)), output=1)["primID"]
        fvis[pid_[pid_ >= 0]] = True
    fvis |= ~np.isin(person, list(FDv.GLASSES))
    for p, (x0, x1, y0, y1, z0, z1, fc) in BOX.items():
        fr = (person == p) & (L == fc) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
        s_ = fr[fa0] & fr[fb0]
        n_, cc_ = _cc(_coo((np.ones(s_.sum()), (fa0[s_], fb0[s_])), shape=(len(F), len(F))), directed=False)
        ca_ = np.bincount(cc_, weights=area * fr, minlength=n_)
        lock |= fr & (ca_[cc_] >= 1.0) & fvis        # real frame pieces, the surface the front camera sees; the walls
                                                     # are kept by the data term, cheek strips behind the rim cleaned
    import lens_clear as LC                          # ... but nothing inside a lens opening is locked as frame
    import face_design as FD0
    Dd0 = np.load(H / "views" / "face_cls.npy")
    for p in FD0.GLASSES:
        r0_, c0_, hl_, _fc = LC.holes_of(Dd0, p)
        cq = ((c[:, 0] - FD0.FX0) * FD0.PPM).astype(int) - c0_; rq = ((FD0.FZ1 - c[:, 2]) * FD0.PPM).astype(int) - r0_
        okq = (person == p) & (cq >= 0) & (cq < hl_.shape[1]) & (rq >= 0) & (rq < hl_.shape[0])
        inh = np.zeros(len(F), bool); inh[okq] = hl_[rq[okq], cq[okq]]
        lock &= ~(inh & (L == _fc))
    for p, (x0, x1, z0, z1) in MG.MOUTHBOX.items():       # the teeth crescent / mouth: real pieces only, specks cleaned
        mo = (person == p) & np.isin(L, [1, 2]) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
        s_ = mo[fa0] & mo[fb0] & (L[fa0] == L[fb0])
        n_, cc_ = _cc(_coo((np.ones(s_.sum()), (fa0[s_], fb0[s_])), shape=(len(F), len(F))), directed=False)
        ca_ = np.bincount(cc_, weights=area * mo, minlength=n_)
        lock |= mo & (ca_[cc_] >= 1.0)
    lock |= (person == 0) & (L == 1) & (c[:, 2] < 92) & (c[:, 2] > 60)          # grandpa's buttons
    # designed shapes keep their drawn edges (like the base): faces in eye/brow/mouth windows that match the design
    import face_design as FD
    Dd = np.load(H / "views" / "face_cls.npy")
    colp = ((c[:, 0] - FD.FX0) * FD.PPM).astype(int); rowp = ((FD.FZ1 - c[:, 2]) * FD.PPM).astype(int)
    inm = (colp >= 0) & (colp < Dd.shape[1]) & (rowp >= 0) & (rowp < Dd.shape[0])
    dv = np.full(len(F), -1); dv[inm] = Dd[rowp[inm], colp[inm]]
    fw = np.zeros(len(F), bool)
    for _nm, (ex, ez), (hx, hz), _ in EP.EYES:
        fw |= (np.abs(c[:, 0] - ex) < hx + 1.5) & (c[:, 2] > ez - hz - 1.0) & (c[:, 2] < ez + hz + 6.0)
    for p_, (x0, x1, z0, z1) in MG.MOUTHBOX.items():       # mouths are not design-locked (teeth = SAM crescent)
        fw &= ~((person == p_) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1))
    from scipy import ndimage as _ndi
    k_ = int(0.15 * FD.PPM) * 2 + 1
    uni = (_ndi.minimum_filter(Dd, size=k_) == _ndi.maximum_filter(Dd, size=k_))     # design uniform for 0.15 mm
    un = np.zeros(len(F), bool); un[inm] = uni[rowp[inm], colp[inm]]
    cand = np.flatnonzero(fw & (dv == L) & (L != 0) & un & (nrm[:, 1] < -0.3))
    org_ = np.stack([c[cand, 0], np.full(len(cand), -300.0), c[cand, 2]], 1).astype(np.float32)
    yh_ = -300.0 + _sc.run(org_, np.tile(np.array([0, 1, 0], np.float32), (len(cand), 1)), output=1)["tfar"]
    vis_ = np.abs(c[cand, 1] - yh_) < 0.15           # the design is what the front camera sees: hidden faces are not locked
    lock[cand[vis_]] = True                          # inside designed features only (not skin); edges cleanable
    print(f"design lock: {vis_.sum():,} visible faces, {(~vis_).sum():,} hidden ones left free", flush=True)
    idx = np.flatnonzero(reg)
    pos = -np.ones(len(F), np.int64); pos[idx] = np.arange(len(idx))
    fa, fb, ev = meshops.face_adjacency(F, len(V))
    e = reg[fa] & reg[fb] & (person[fa] == person[fb])
    fa, fb, ev = fa[e], fb[e], ev[e]
    elen = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
    cosang = np.clip((nrm[fa] * nrm[fb]).sum(1), -1, 1)
    theta = np.arccos(cosang)
    concave = ((c[fb] - c[fa]) * nrm[fa]).sum(1) > 0
    g = np.where(concave, np.exp(-theta / T_CONCAVE), np.exp(-theta / T_CONVEX))
    lam = 1.0
    mu = ml * lam
    w = mu * elen * g
    i, j = pos[fa], pos[fb]
    lab = L[idx].copy(); lab0 = lab.copy()
    a_ = area[idx]; per = person[idx]; lk = lock[idx]
    n = len(idx)

    def unary(l):                           # cost of label l for every node
        u = lam * a_ * (l != lab0)
        u = np.where(ALLOW[per, l], u, BIG)
        u = np.where(lk & (l != lab0), BIG, u)
        return u

    def energy(lb):
        return float(np.choose(np.zeros(1, int), [0]) if False else
                     sum(unary(k)[lb == k].sum() for k in np.unique(lb)) + w[lb[i] != lb[j]].sum())

    labels = [k for k in range(10) if ALLOW[per, k].any()]
    print(f"crease cut: {n:,} faces, {len(w):,} edges, mu/lambda {ml}, labels {labels}, "
          f"E0 {energy(lab):.1f}", flush=True)
    for cyc in range(2):
        changed = 0
        for al in labels:
            cur = lab
            u_keep = np.zeros(n)
            for k in np.unique(cur):
                m = cur == k
                u_keep[m] = unary(k)[m]
            u_al = unary(al)
            # pairwise expansion terms: A=E(0,0) B=E(0,1) C=E(1,0) D=E(1,1)
            li, lj = cur[i], cur[j]
            A = w * (li != lj); B = w * (li != al); C = w * (al != lj); D = np.zeros_like(w)
            cap = B + C - A - D
            cap = np.maximum(cap, 0)
            # unary contributions from pairwise decomposition
            ui1 = u_al.copy(); ui0 = u_keep.copy()
            np.add.at(ui1, i, C - A)
            np.add.at(ui1, j, D - C)
            G = maxflow.Graph[float](n, len(w))
            nodes = G.add_nodes(n)
            # x=1 (take alpha) <=> sink segment; source cap paid when x=1, sink cap paid when x=0
            d = ui1 - ui0
            G.add_grid_tedges(nodes, np.maximum(d, 0), np.maximum(-d, 0))
            G.add_edges(i, j, cap, np.zeros_like(cap))
            G.maxflow()
            x = G.get_grid_segments(nodes)
            new = np.where(x, al, cur)
            if energy(new) < energy(cur) - 1e-9:
                changed += int((new != cur).sum()); lab = new
        print(f"  cycle {cyc + 1}: {changed} relabels, E {energy(lab):.1f} ({time.time() - t0:.0f}s)", flush=True)
        if not changed:
            break
    L2 = L.copy(); L2[idx] = lab
    ch = idx[lab != lab0]
    print(f"changed {len(ch):,} faces, {area[ch].sum():.1f} mm2 | " + ", ".join(
        f"{NAMES[p]} {area[ch][person[ch] == p].sum():.1f}" for p in range(6)))
    np.savez(dst, v=V, f=F.astype(np.int32), l=L2.astype(np.uint8), parent=par)
    print("wrote", dst, f"({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()

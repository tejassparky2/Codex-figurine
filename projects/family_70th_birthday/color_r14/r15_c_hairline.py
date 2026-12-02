"""Round 15, step C: hairline at the circled temples. The general pass in round 14 stopped where the texture is light.
Here the hair side is recognised from the sculpt itself: hair is striated (strand ridges every 0.3-0.8 mm), skin is
smooth. "Strandness" = local mean of squared concavity at 0.2 mm scale, calibrated on sure hair and sure skin of the
same spot; it replaces the texture as the prior of the crease cut (snap.snap).
usage: python r15_c_hairline.py in.npz out.npz"""
import sys, numpy as np
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree
import geo, snap
from s4_hair import relabel, no_new_islands, no_thin_changes, HAIR
SPOTS = [("r15-gm-1", 1, (-35.9, -8.8, 114.3), 7.0)]
# these two were tried with the cut and got worse (strands lost their colour / a notch); their edge already sits on the
# sculpt, it is only stepped: a 0.35 mm isotropic majority smooth, nothing else
SMOOTH = [("r15-mom-1", 4, (49.9, -14.1, 119.1), 5.0, 0.35), ("r15-girl-1", 3, (16.2, -17.4, 72.5), 5.0, 0.35)]


def strandness(V, F, idx):
    sub = F[idx]; vid, inv = np.unique(sub, return_inverse=True); Fl = inv.reshape(-1, 3); P = V[vid]
    n = np.cross(P[Fl[:, 1]] - P[Fl[:, 0]], P[Fl[:, 2]] - P[Fl[:, 0]])
    vn = np.zeros_like(P)
    for k in range(3): np.add.at(vn, Fl[:, k], n)
    vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
    ii = np.concatenate([Fl[:, 0], Fl[:, 1], Fl[:, 2], Fl[:, 1], Fl[:, 2], Fl[:, 0]]); jj = np.concatenate([Fl[:, 1], Fl[:, 2], Fl[:, 0], Fl[:, 0], Fl[:, 1], Fl[:, 2]])
    W = coo_matrix((np.ones(len(ii)), (ii, jj)), shape=(len(P), len(P))).tocsr(); W.data[:] = 1; deg = np.maximum(np.asarray(W.sum(1)).ravel(), 1)
    S = P.copy()
    for _ in range(8): S = 0.5 * S + 0.5 * (W @ S) / deg[:, None]
    q = (((S - P) * vn).sum(1)) ** 2
    for _ in range(80): q = 0.5 * q + 0.5 * (W @ q) / deg
    return np.sqrt(q[Fl].mean(1))


if __name__ == "__main__":
    z = np.load(sys.argv[1]); V, F, L, par = z["v"], z["f"].astype(np.int64), z["l"].astype(np.int16), z["parent"]
    prot, keep, frm0 = z["prot"], z["frm"], z["frm0"]; per = geo.person_of(par)
    for name, p, c, rad in SPOTS:
        lab = HAIR[p]; cen = V[F].mean(1); d = np.linalg.norm(cen - np.array(c), axis=1)
        region = (per == p) & (d < rad); fixed = prot | frm0 | (d > rad - 0.8)
        idx = np.flatnonzero(region); s = strandness(V, F, idx)
        A = region & (L == lab) & ~fixed
        fa, fb = geo.adjacency(F[idx]); a_ = (L[idx] == lab); bd = a_[fa] != a_[fb]
        cl = cen[idx]; db, _ = cKDTree((cl[fa[bd]] + cl[fb[bd]]) / 2).query(cl)
        sh = np.median(s[a_ & (db > 1.5)]); ss = np.median(s[~a_ & (db > 2.0) & (L[idx] == geo.SKIN)])
        pr = np.clip((np.log(s + 1e-9) - 0.5 * (np.log(sh) + np.log(ss))) / (0.5 * (np.log(sh) - np.log(ss))), -1, 1)
        prior = np.zeros(len(F)); prior[idx] = pr
        print(name, "strandness hair %.4f skin %.4f" % (sh, ss), flush=True)
        for it in range(2):
            V, F, L, (region, fixed, par, per, prot, keep, frm0, wasA, prior), A = snap.snap(
                V, F, L, A, region, fixed, [par, per, prot, keep, frm0, A.copy(), prior], R=2.5, eps=0.05, fixed_side=(L == lab) & ~prot)
            A = no_new_islands(F, A, wasA); A = no_thin_changes(V, F, A, wasA, region & ~fixed)
            L = relabel(V, F, L, A, wasA, lab, region & ~fixed)
    sys.path.insert(0, str(geo.JOB.parents[1] / "scripts"))
    from regularize_labels import smooth_mm
    for name, p, c, rad, r in SMOOTH:
        cen = V[F].mean(1); d = np.linalg.norm(cen - np.array(c), axis=1); idx = np.flatnonzero((per == p) & (d < rad + 1.0))
        vid, inv = np.unique(F[idx], return_inverse=True); Fs = inv.reshape(-1, 3); Vs = V[vid]
        Ls = smooth_mm(Vs, Fs, L[idx].copy(), r, protect=(prot | frm0)[idx], may_change=(d[idx] < rad), labels_only=[geo.SKIN, HAIR[p]], log=lambda *a: None)
        print(name, "smoothed faces changed:", int((Ls != L[idx]).sum()), flush=True); L[idx] = Ls
    np.savez(sys.argv[2], v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=par, prot=prot, frm=keep, frm0=frm0)

"""q4 freeze: label changes A -> B of one person by nearest-centroid transfer (B faces are A faces or their cut
children), split into inside / outside the eye boxes of the person's frame; components of the outside changes listed.
usage: q4_freeze.py A.npz B.npz who [OUT.npy]"""
import sys, json
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from pathlib import Path
H = Path(__file__).resolve().parent
a, b, who = np.load(sys.argv[1]), np.load(sys.argv[2]), sys.argv[3]
fr = json.load(open(H / "work" / "frames.json"))[who]
o, R, U, N = (np.asarray(fr[k], float) for k in ("origin", "right", "up", "normal"))
pid = {"groom": 0, "bride": 1}[who]
def prep(z):
    V = z["v"].astype(float); F = z["f"].astype(np.int64); c = V[F].mean(1)
    A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
    return V, F, c, A
Va, Fa, ca, Aa = prep(a); Vb, Fb, cb, Ab = prep(b)
sa = (a["person"] == pid) & (np.linalg.norm(ca - o, axis=1) < 16); sb = (b["person"] == pid) & (np.linalg.norm(cb - o, axis=1) < 16)
ia = np.flatnonzero(sa); _, k = cKDTree(ca[ia]).query(cb[sb]); la = a["l"][ia][k]; lb = b["l"][sb]
ib = np.flatnonzero(sb); ch = ib[la != lb]; fromL = la[la != lb]
q = cb[ch] - o; u, v, n = q @ R, q @ U, q @ N
eyebox = (np.abs(u) > 1.8) & (np.abs(u) < 6.6) & (v > -1.0) & (v < 1.7)
print(f"{who}: changed {Ab[ch].sum():.3f} mm2 ({len(ch)} faces); inside eye boxes {Ab[ch[eyebox]].sum():.3f}, OUTSIDE {Ab[ch[~eyebox]].sum():.3f}")
oc = ch[~eyebox]
if len(oc):
    M = coo_matrix((np.ones(3 * len(oc)), (np.repeat(np.arange(len(oc)), 3), Fb[oc].ravel())), shape=(len(oc), len(Vb))).tocsr()
    nc, cp = connected_components(M @ M.T, directed=False); ar = np.bincount(cp, Ab[oc], nc)
    for i in np.argsort(-ar)[:8]:
        m = cp == i; qq = cb[oc[m]] - o
        tr = {f"{x}->{y}": round(float(Ab[oc[m]][(fromL[~eyebox][m] == x) & (b['l'][oc[m]] == y)].sum()), 3) for x in range(6) for y in range(6) if x != y}
        tr = {kk: vv for kk, vv in tr.items() if vv > 0}
        print(f"  {ar[i]:.3f} mm2 at u {np.mean(qq @ R):+.2f} v {np.mean(qq @ U):+.2f} n {np.mean(qq @ N):+.2f}  {tr}")
# whole-model check: other person untouched
other = 1 - pid
oa = np.bincount(a["l"][a["person"] == other], Aa[a["person"] == other], 6); ob = np.bincount(b["l"][b["person"] == other], Ab[b["person"] == other], 6)
print("other person label area delta", np.round(ob - oa, 4).tolist())
if len(sys.argv) > 4:
    mk = np.zeros(len(Fb), bool); mk[oc] = True; np.save(sys.argv[4], mk)

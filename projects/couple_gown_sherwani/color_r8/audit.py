"""Jaggedness audit of every a|b colour boundary in a region of a part (view-free): chains of mesh edges between the two
labels, each measured like pipeline.boundary.raggedness (wiggle = excess turning per mm of the 0.3 mm-smoothed curve,
rms = deviation from a 1 mm quadratic fit), plus local hot spots (sliding 2 mm windows).
usage: audit.py part.npz A B "x0,x1,y0,y1,z0,z1" [--min 1.0] [--top 30] [--json out.json]
A, B: label ids (0 skin, 1 black, 2 white, 3 gold, 4 purple)."""
import sys, json
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from pipeline import boundary as B
import speed


def chains(V, F, L, a, b, box, prot=None):
    cen = speed.face_geometry(V, F)[0]
    ids = np.flatnonzero(((cen >= box[0::2]) & (cen <= box[1::2])).all(1))
    topo = B.Topo(V, F, ids)
    Ls = L[ids].astype(np.int64)
    eid = B.pair_edges(topo, Ls, a, b)
    ev = topo.ev[eid]
    nrm = topo.normal[topo.fa[eid]] + topo.normal[topo.fb[eid]]
    vn = np.zeros((len(topo.V), 3)); np.add.at(vn, ev[:, 0], nrm); np.add.at(vn, ev[:, 1], nrm)
    out = []
    for ch in B._chains(ev, topo.V):
        closed = len(ch) > 3 and ch[0] == ch[-1]
        P = topo.V[ch]
        ln = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
        n = vn[ch].sum(0); n /= max(np.linalg.norm(n), 1e-12)
        out.append(dict(P=P, closed=bool(closed), length=ln, n=n, vn=vn[ch]))
    return out


def local_wiggle(P, vn, closed, win=2.0):
    """excess turning per mm in sliding windows of `win` mm -> (centres, values)"""
    Q, length = B._resample(P, closed)
    if len(Q) < 12:
        return np.zeros((0, 3)), np.zeros(0)
    W = gaussian_filter1d(Q, B.SIGMA_WIG / B.STEP, axis=0, mode="wrap" if closed else "nearest")
    d = np.diff(W, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
    # normal per sample: nearest chain vertex normal
    from scipy.spatial import cKDTree
    _, j = cKDTree(P).query(Q[1:-1]); nn = vn[j]; nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12)
    cr = np.cross(d[:-1], d[1:])
    ang = np.arctan2((cr * nn).sum(1), (d[:-1] * d[1:]).sum(1))
    k = int(win / B.STEP)
    if len(ang) < k + 2:
        return Q[len(Q) // 2][None], np.array([max(np.abs(ang).sum() - abs(ang.sum()), 0) / max(length, 1e-9)])
    cs = np.r_[0, np.cumsum(np.abs(ang))]; cn = np.r_[0, np.cumsum(ang)]
    st = np.arange(0, len(ang) - k, max(1, k // 4))
    val = ((cs[st + k] - cs[st]) - np.abs(cn[st + k] - cn[st])) / win
    return Q[st + k // 2 + 1], val


def audit(V, F, L, a, b, box, min_len=1.0):
    rows = []
    for c in chains(V, F, L, a, b, box):
        if c["length"] < min_len:
            continue
        ln, rms, ta, tn = B.chain_stats(c["P"], c["n"], c["closed"])
        cw, vw = local_wiggle(c["P"], c["vn"], c["closed"])
        hot = [(np.round(cw[i], 2).tolist(), round(float(vw[i]), 2)) for i in np.argsort(-vw)[:3]] if len(vw) else []
        rows.append(dict(closed=bool(c["closed"]), mid=np.round(c["P"][len(c["P"]) // 2], 2).tolist(), start=np.round(c["P"][0], 2).tolist(),
                         end=np.round(c["P"][-1], 2).tolist(), length=round(ln, 2),
                         wiggle=round(max(ta - tn, 0) / max(ln, 1e-9), 3), rms=round(rms, 4),
                         hot=hot, maxloc=round(float(vw.max()), 2) if len(vw) else 0.0))
    return rows


if __name__ == "__main__":
    a = sys.argv
    z = np.load(a[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
    A, Bl = int(a[2]), int(a[3]); box = np.array([float(x) for x in a[4].split(",")])
    mn = float(a[a.index("--min") + 1]) if "--min" in a else 1.0
    top = int(a[a.index("--top") + 1]) if "--top" in a else 30
    rows = audit(V, F, L, A, Bl, box, mn)
    tot = sum(r["length"] for r in rows)
    print(f"{len(rows)} chains >= {mn} mm, {tot:.1f} mm; length-weighted wiggle "
          f"{sum(r['wiggle'] * r['length'] for r in rows) / max(tot, 1e-9):.3f}")
    for r in sorted(rows, key=lambda r: -r["maxloc"])[:top]:
        print(f"len {r['length']:6.2f} wig {r['wiggle']:.3f} rms {r['rms']:.4f} maxloc {r['maxloc']:.2f} "
              f"mid {r['mid']} hot {r['hot'][:2]}")
    if "--json" in a:
        json.dump(rows, open(a[a.index("--json") + 1], "w"), indent=1)

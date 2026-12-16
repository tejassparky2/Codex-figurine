"""partmap_score.py: score ANY per-face colour or part map against the accepted colours of the same figurine.

One scorer for Tripo Studio's Segment output, our own scripts/auto/partmap.py, auto_colour.py and anything else, so the
numbers can be compared (shared version of projects/couple_bust_glasses_saree/color_tseg/tools/t1_compare.py + t2_diff.py).

  TRUTH  one or more accepted part npz (v, f, l [+ cap = glue faces, left out] [+ ignore]); several are joined.
         --overlay brush_gold=6 : faces where that bool array is set take that label (gold brushed over purple).
  PRED   npz with v, f and `l` (a colour per face, same palette order as the truth), or `part` (a part id per face:
         every part then takes the ONE truth colour that covers most of it = the best any naming of the parts could
         reach; this is how the Tripo maps were scored, and it flatters a part map), or a segmented GLB (--glb-frame).
  The two meshes may differ (edge cuts, re-export): each PRED face takes the truth of the nearest truth face centre;
  faces further than --tol mm from any truth face are left out and counted.

What is reported (all areas in mm2 on the PRED mesh)
  differs %          area whose colour differs from the accepted colour / compared area       (the headline number)
  per colour         accepted area, recall (accepted colour found), precision, and the biggest connected miss
  gaps               connected areas >= --gap mm2 where the two differ, biggest first (what an owner would circle)
  small parts        accepted pieces of --small LO,HI mm2 (connected, one colour): kept when >= 50 % of the piece has
                     its colour in PRED
  edge distance      from every accepted colour edge to the nearest PRED colour edge, length weighted: median, 95 %,
                     share within 0.2 / 0.4 mm; and the reverse (PRED edges with no accepted edge near = extra edges)
  --skip white,red   also print the headline with those accepted colours left out (face features our face tools draw)

usage:
  python scripts/qa/partmap_score.py PRED.npz TRUTH.npz [TRUTH2.npz ...] --names skin,black,white,... [--overlay brush_gold=6]
         [--parts] [--glb-frame "x,-z,y*130"] [--skip white,red] [--tol 0.6] [--gap 20] [--small 0.5,150] [--json OUT.json] [--name N]
         [--save DIFF.npz]   (v, f, pred, truth, ok on the PRED mesh, for render sheets)
import: partmap_score.score(Vp, Fp, pred, Vt, Ft, Lt, names, ...) -> dict
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT))


def weld(V, F, decimals=4, snap_open=0.005):
    """vertices that share a position become one (segmented exports duplicate them at part borders and UV seams).
    Part borders of a segmented GLB can sit ~0.001 mm apart: vertices on OPEN edges closer than snap_open mm are joined too."""
    u, inv = np.unique(np.round(V, decimals), axis=0, return_inverse=True)
    F = inv.ravel()[F]
    if snap_open:
        nv = len(u)
        a = F[:, [0, 1, 2]].ravel(); b = F[:, [1, 2, 0]].ravel()
        key = np.minimum(a, b).astype(np.int64) * nv + np.maximum(a, b)
        k, c = np.unique(key, return_counts=True)
        bv = np.unique(np.r_[k[c == 1] // nv, k[c == 1] % nv])
        if len(bv):
            pr = cKDTree(u[bv]).query_pairs(snap_open, output_type="ndarray")
            if len(pr):
                lab = connected_components(coo_matrix((np.ones(len(pr), np.int8), (pr[:, 0], pr[:, 1])), shape=(len(bv),) * 2), directed=False)[1]
                first = np.full(lab.max() + 1, -1); first[lab[::-1]] = bv[::-1]
                m = np.arange(nv); m[bv] = first[lab]
                F = m[F]
    return u, F


def adjacency(F, nv):
    """manifold face pairs -> fa, fb, edge vertex pairs."""
    a = F[:, [0, 1, 2]].ravel(); b = F[:, [1, 2, 0]].ravel()
    lo = np.minimum(a, b).astype(np.int64); hi = np.maximum(a, b).astype(np.int64)
    key = lo * nv + hi
    o = np.argsort(key, kind="stable"); ks = key[o]
    start = np.flatnonzero(np.r_[True, ks[1:] != ks[:-1]]); cnt = np.diff(np.r_[start, len(ks)])
    two = start[cnt == 2]; h1, h2 = o[two], o[two + 1]
    return h1 // 3, h2 // 3, np.stack([lo[h1], hi[h1]], 1)


def areas(V, F):
    return np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2


def load_truth(paths, overlays):
    Vs, Fs, Ls, Ks = [], [], [], []; off = 0
    for p in paths:
        z = np.load(p)
        v = z["v"].astype(np.float64); f = z["f"].astype(np.int64); l = z["l"].astype(np.int64).copy()
        for key, lab in overlays:
            if key in z.files:
                l[z[key].astype(bool)] = lab
        keep = np.ones(len(f), bool)
        for key in ("cap", "ignore"):
            if key in z.files:
                keep &= ~z[key].astype(bool)
        Vs.append(v); Fs.append(f + off); Ls.append(l); Ks.append(keep); off += len(v)
    return np.vstack(Vs), np.vstack(Fs), np.concatenate(Ls), np.concatenate(Ks)


def load_pred(path, frame=None):
    """-> V, F, labels or None, parts or None"""
    if str(path).lower().endswith(".glb"):
        from glbread import load_parts
        V, F, P = [], [], []; off = 0
        for i, q in enumerate(load_parts(path)):
            V.append(q[1]); F.append(q[2] + off); P.append(np.full(len(q[2]), i)); off += len(q[1])
        V = np.vstack(V).astype(np.float64); F = np.vstack(F).astype(np.int64)
        if frame:
            V = apply_frame(V, frame)
        return V, F, None, np.concatenate(P)
    z = np.load(path)
    V = z["v"].astype(np.float64); F = z["f"].astype(np.int64)
    if frame:
        V = apply_frame(V, frame)
    return V, F, (z["l"].astype(np.int64) if "l" in z.files else None), (z["part"].astype(np.int64) if "part" in z.files else None)


def apply_frame(V, spec):
    """ "x,-z,y*130" : new axes from old ones, then a scale."""
    ax, _, sc = spec.partition("*")
    out = []
    for t in ax.split(","):
        t = t.strip(); s = -1.0 if t.startswith("-") else 1.0
        out.append(s * V[:, "xyz".index(t.lstrip("+-"))])
    return np.stack(out, 1) * (float(sc) if sc else 1.0)


def edge_points(V, F, L, keep=None):
    """midpoints + lengths of the edges between two colours (both faces kept)."""
    fa, fb, e = adjacency(F, len(V))
    m = L[fa] != L[fb]
    if keep is not None:
        m &= keep[fa] & keep[fb]
    e = e[m]
    return (V[e[:, 0]] + V[e[:, 1]]) / 2, np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1)


def wpct(d, w, q):
    o = np.argsort(d); c = np.cumsum(w[o]); return float(d[o][np.searchsorted(c, q / 100.0 * c[-1])]) if len(d) else float("nan")


def edge_stats(Pa, La, Pb):
    if len(Pa) == 0 or len(Pb) == 0:
        return dict(n=int(len(Pa)), length=float(La.sum()) if len(Pa) else 0.0)
    d = cKDTree(Pb).query(Pa, workers=-1)[0]
    tot = La.sum()
    return dict(length=round(float(tot), 1), p50=round(wpct(d, La, 50), 3), p95=round(wpct(d, La, 95), 3),
                within02=round(float(La[d <= 0.2].sum() / tot), 4), within04=round(float(La[d <= 0.4].sum() / tot), 4),
                within08=round(float(La[d <= 0.8].sum() / tot), 4))


def score(Vp, Fp, pred, Vt, Ft, Lt, names, keep_t=None, parts=None, tol=0.6, gap=20.0, small=(0.5, 150.0), skip=(), log=print):
    """pred: colour per PRED face (or None with parts = part id per face -> best colour per part)."""
    K = len(names)
    keep_t = np.ones(len(Ft), bool) if keep_t is None else keep_t
    Vp, Fp = weld(Vp, Fp)
    A = areas(Vp, Fp); C = Vp[Fp].mean(1)
    Ct = Vt[Ft].mean(1)
    same = len(Fp) == len(Ft) and np.abs(C - Ct).max() < 1e-6
    if same:
        truth = Lt.copy(); ok = keep_t.copy()
    else:
        ti = np.flatnonzero(keep_t)
        d, i = cKDTree(Ct[ti]).query(C, workers=-1)
        truth = Lt[ti][i]; ok = d < tol
    out = dict(faces=int(len(Fp)), same_mesh=bool(same), compared_mm2=round(float(A[ok].sum()), 1),
               left_out_mm2=round(float(A[~ok].sum()), 1))
    if pred is None:                                           # part map: best single colour per part
        pred = np.zeros(len(Fp), np.int64); plist = []
        for k in np.unique(parts):
            m = parts == k
            a = np.bincount(truth[m & ok], A[m & ok], K)
            b = int(a.argmax()); pred[m] = b
            plist.append(dict(part=int(k), mm2=round(float(A[m].sum()), 1), colour=names[b], pure=round(float(a[b] / max(a.sum(), 1e-9)), 3)))
        out["parts"] = plist; out["oracle_naming"] = True
    pred = np.asarray(pred).astype(np.int64)
    bad = (pred != truth) & ok
    out["differs_mm2"] = round(float(A[bad].sum()), 1)
    out["differs_pct"] = round(100.0 * float(A[bad].sum()) / max(float(A[ok].sum()), 1e-9), 2)
    sk = [names.index(s) for s in skip if s in names]
    if sk:
        o2 = ok & ~np.isin(truth, sk)
        out["differs_pct_without_" + "_".join(skip)] = round(100.0 * float(A[bad & o2].sum()) / max(float(A[o2].sum()), 1e-9), 2)
    # connected disagreement areas (same accepted colour, same predicted colour)
    fa, fb, e = adjacency(Fp, len(Vp))
    k = bad[fa] & bad[fb] & (pred[fa] == pred[fb]) & (truth[fa] == truth[fb])
    n = len(Fp)
    comp = connected_components(coo_matrix((np.ones(k.sum(), np.int8), (fa[k], fb[k])), shape=(n, n)), directed=False)[1]
    ar = np.bincount(comp, A * bad, minlength=comp.max() + 1)
    big = np.argsort(-ar)[:400]; rep = np.zeros(len(ar), np.int64)
    first = np.full(len(ar), -1); idx = np.flatnonzero(bad); first[comp[idx][::-1]] = idx[::-1]
    gaps = []
    for u in big:
        if ar[u] < gap:
            break
        g = first[u]; m = (comp == u) & bad
        gaps.append(dict(mm2=round(float(ar[u]), 1), accepted=names[truth[g]], pred=names[pred[g]],
                         at=[round(float(x), 1) for x in C[m].mean(0)]))
    out["gaps"] = gaps
    per = {}
    for j in range(K):
        t = ok & (truth == j); p = ok & (pred == j)
        if not t.any() and not p.any():
            continue
        at = float(A[t].sum()); hit = float(A[t & p].sum()); ap_ = float(A[p].sum())
        mx = max([g["mm2"] for g in gaps if g["accepted"] == names[j]], default=0.0)
        per[names[j]] = dict(accepted_mm2=round(at, 1), pred_mm2=round(ap_, 1), recall=round(hit / at, 4) if at else None,
                             precision=round(hit / ap_, 4) if ap_ else None,
                             iou=round(hit / max(at + ap_ - hit, 1e-9), 4), biggest_miss_mm2=mx)
    out["colours"] = per
    # small accepted pieces
    k = ok[fa] & ok[fb] & (truth[fa] == truth[fb])
    tc = connected_components(coo_matrix((np.ones(k.sum(), np.int8), (fa[k], fb[k])), shape=(n, n)), directed=False)[1]
    ta = np.bincount(tc, A * ok, minlength=tc.max() + 1); th = np.bincount(tc, A * (ok & ~bad), minlength=tc.max() + 1)
    sel = np.flatnonzero((ta >= small[0]) & (ta <= small[1]))
    fi = np.full(len(ta), -1); io = np.flatnonzero(ok); fi[tc[io][::-1]] = io[::-1]
    sp = {}; lost = []
    for u in sel:
        nm = names[truth[fi[u]]]; kept = th[u] >= 0.5 * ta[u]
        d_ = sp.setdefault(nm, dict(pieces=0, kept=0, mm2=0.0, kept_mm2=0.0))
        d_["pieces"] += 1; d_["kept"] += int(kept); d_["mm2"] += float(ta[u]); d_["kept_mm2"] += float(th[u])
        if not kept and ta[u] >= 2.0:
            lost.append(dict(colour=nm, mm2=round(float(ta[u]), 1), at=[round(float(x), 1) for x in C[fi[u]]]))
    for d_ in sp.values():
        d_["mm2"] = round(d_["mm2"], 1); d_["kept_mm2"] = round(d_["kept_mm2"], 1)
    out["small_parts"] = sp; out["small_parts_lost"] = sorted(lost, key=lambda r: -r["mm2"])[:40]
    # edges: accepted edges on the accepted mesh, predicted edges on the predicted mesh
    Pt, Lnt = edge_points(Vt, Ft, Lt, keep_t)
    Pp, Lnp = edge_points(Vp, Fp, pred, ok)
    out["edge_accepted_to_pred"] = edge_stats(Pt, Lnt, Pp)
    out["edge_pred_to_accepted"] = edge_stats(Pp, Lnp, Pt)
    if sk:                                                     # the same, without the edges of the skipped colours
        fa_t, fb_t, e_t = adjacency(Ft, len(Vt))
        m = (Lt[fa_t] != Lt[fb_t]) & keep_t[fa_t] & keep_t[fb_t] & ~np.isin(Lt[fa_t], sk) & ~np.isin(Lt[fb_t], sk)
        e_t = e_t[m]
        P2 = (Vt[e_t[:, 0]] + Vt[e_t[:, 1]]) / 2; L2 = np.linalg.norm(Vt[e_t[:, 0]] - Vt[e_t[:, 1]], axis=1)
        out["edge_accepted_to_pred_without_" + "_".join(skip)] = edge_stats(P2, L2, Pp)
    out["_arrays"] = dict(v=Vp, f=Fp, pred=pred, truth=truth, ok=ok)
    return out


def show(r, name, log=print):
    log(f"== {name}: differs {r['differs_pct']} % ({r['differs_mm2']} of {r['compared_mm2']} mm2; left out {r['left_out_mm2']} mm2)"
        + ("  [best colour per part: flatters the map]" if r.get("oracle_naming") else ""))
    for k_, v in r.items():
        if k_.startswith("differs_pct_without"):
            log(f"   {k_}: {v} %")
    log("   colour     accepted mm2   recall  precision   IoU   biggest miss mm2")
    for nm, d in r["colours"].items():
        f = lambda x: "   -  " if x is None else f"{100 * x:6.1f}"
        log(f"   {nm:<9} {d['accepted_mm2']:11.1f}  {f(d['recall'])}   {f(d['precision'])}  {f(d['iou'])}   {d['biggest_miss_mm2']:8.1f}")
    log(f"   gaps >= limit: {len(r['gaps'])}; biggest: " + "; ".join(f"{g['mm2']} mm2 accepted {g['accepted']} / pred {g['pred']} at {g['at']}" for g in r["gaps"][:8]))
    log("   small accepted pieces kept: " + ", ".join(f"{nm} {d['kept']}/{d['pieces']} ({d['kept_mm2']}/{d['mm2']} mm2)" for nm, d in r["small_parts"].items()))
    for key in [k_ for k_ in r if k_.startswith("edge_")]:
        e = r[key]
        if "p95" in e:
            log(f"   {key}: median {e['p50']} mm, 95 % {e['p95']} mm, within 0.2 mm {100 * e['within02']:.1f} %, 0.4 mm {100 * e['within04']:.1f} %, 0.8 mm {100 * e['within08']:.1f} % (of {e['length']} mm)")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pred"); ap.add_argument("truth", nargs="+")
    ap.add_argument("--names", required=True); ap.add_argument("--overlay", action="append", default=[])
    ap.add_argument("--parts", action="store_true", help="score `part` ids with the best colour per part")
    ap.add_argument("--glb-frame", help='axes + scale that bring PRED into the truth frame, e.g. "x,-z,y*130"')
    ap.add_argument("--skip", default=""); ap.add_argument("--tol", type=float, default=0.6)
    ap.add_argument("--gap", type=float, default=20.0); ap.add_argument("--small", default="0.5,150")
    ap.add_argument("--json"); ap.add_argument("--name"); ap.add_argument("--save")
    a = ap.parse_args(argv)
    names = a.names.split(",")
    ov = [(s.split("=")[0], int(s.split("=")[1])) for s in a.overlay]
    Vt, Ft, Lt, keep = load_truth(a.truth, ov)
    Vp, Fp, pl, pp = load_pred(a.pred, a.glb_frame)
    if a.parts or pl is None:
        if pp is None:
            raise SystemExit("PRED has no `l` and no `part`")
        pl = None
    r = score(Vp, Fp, pl, Vt, Ft, Lt, names, keep, parts=pp, tol=a.tol, gap=a.gap,
              small=tuple(float(x) for x in a.small.split(",")), skip=[s for s in a.skip.split(",") if s])
    arr = r.pop("_arrays")
    show(r, a.name or Path(a.pred).stem)
    if a.save:
        np.savez(a.save, **arr)
    if a.json:
        r["name"] = a.name or Path(a.pred).stem
        Path(a.json).write_text(json.dumps(r, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""edge_score.py: score a colouring by its REGIONS and EDGES against an accepted colouring of the same mesh.

Owner 2026-12-15: which spool a region gets does not matter; colours must sit in their region with clean edges.
So this score never compares colour names.  It compares the colour BOUNDARIES:
  recall@t     share of the accepted edge length that has a predicted edge within t mm      (missing edges, leaks)
  precision@t  share of the predicted edge length that has an accepted edge within t mm     (extra edges, specks,
                                                                                              strands, halos)
  F@t          their harmonic mean.  t = 0.2 mm is print resolution (0.4 mm nozzle), 0.4 and 0.8 are looser.
  extra / missing length in mm at 0.4 mm: what an owner would circle.
  region accuracy: area that agrees after the best one-to-one renaming of the predicted colours (Hungarian).
Reported for the whole model and, with --zone, for the face zone and the body separately.

usage: python scripts/qa/edge_score.py TRUTH.npz PRED.npz [--zone x0,x1,y0,y1,z0,z1] [--json OUT.json] [--name N]
Both npz: v, f, l on the SAME faces (TRUTH may carry `ignore`).  Import: edge_score.score(P, Lt, Lp, ...).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "qa"))
import clay_parts as CP  # noqa: E402

TOLS = (0.2, 0.4, 0.8)


class Edges:
    def __init__(self, P):
        E = P.edges(); self.fa, self.fb = E["fa"], E["fb"]; ev = E["e"]
        self.el = np.linalg.norm(P.V[ev[:, 0]] - P.V[ev[:, 1]], axis=1)
        self.mid = (P.V[ev[:, 0]] + P.V[ev[:, 1]]) / 2


def _pts(E, be, step=0.1):
    """boundary sample points: the edge midpoint, plus the two quarter points on edges longer than 2 x step."""
    return E.mid[be]


def boundary_match(E, Lt, Lp, valid, sel=None, tols=TOLS):
    ok = valid[E.fa] & valid[E.fb]
    bt = ok & (Lt[E.fa] != Lt[E.fb]); bp = ok & (Lp[E.fa] != Lp[E.fb])
    out = dict(truth_len_mm=0.0, pred_len_mm=0.0)
    if sel is not None:
        st, sp = bt & sel, bp & sel
    else:
        st, sp = bt, bp
    out["truth_len_mm"] = float(E.el[st].sum()); out["pred_len_mm"] = float(E.el[sp].sum())
    dt = np.full(int(st.sum()), np.inf); dp = np.full(int(sp.sum()), np.inf)
    if bp.any() and st.any():
        dt = cKDTree(E.mid[bp]).query(E.mid[st], distance_upper_bound=max(tols) * 4)[0]
    if bt.any() and sp.any():
        dp = cKDTree(E.mid[bt]).query(E.mid[sp], distance_upper_bound=max(tols) * 4)[0]
    wt, wp = E.el[st], E.el[sp]
    for t in tols:
        r = float(wt[dt <= t].sum() / max(wt.sum(), 1e-9)); p = float(wp[dp <= t].sum() / max(wp.sum(), 1e-9))
        out[f"recall@{t}"] = r; out[f"precision@{t}"] = p; out[f"F@{t}"] = 2 * r * p / max(r + p, 1e-9)
    out["missing_mm@0.4"] = float(wt[dt > 0.4].sum()); out["extra_mm@0.4"] = float(wp[dp > 0.4].sum())
    # per ACCEPTED colour pair: how much of that edge the colouring found (recall) -> which feature is missed
    K = int(Lt.max()) + 1
    key = np.minimum(Lt[E.fa[st]], Lt[E.fb[st]]) * K + np.maximum(Lt[E.fa[st]], Lt[E.fb[st]])
    pairs = {}
    for kk in np.unique(key):
        m = key == kk
        if wt[m].sum() >= 2.0:
            pairs[f"{int(kk // K)}|{int(kk % K)}"] = dict(len_mm=float(wt[m].sum()), recall02=float(wt[m & (dt <= 0.2)].sum() / wt[m].sum()),
                                                      recall04=float(wt[m & (dt <= 0.4)].sum() / wt[m].sum()),
                                                      missing_mm=float(wt[m & (dt > 0.4)].sum()))
    out["pairs"] = pairs
    return out


def region_accuracy(A, Lt, Lp, valid):
    Kt, Kp = int(Lt.max()) + 1, int(max(Lp.max(), 0)) + 1
    cm = np.zeros((Kt, Kp))
    np.add.at(cm, (Lt[valid], np.clip(Lp[valid], 0, Kp - 1)), A[valid])
    r, c = linear_sum_assignment(-cm)
    return float(cm[r, c].sum() / max(cm.sum(), 1e-9)), float(np.trace(cm[:, :Kt]) / max(cm.sum(), 1e-9)) if Kp >= Kt else 0.0


def score(P, Lt, Lp, ignore=None, zone=None, E=None):
    E = E or Edges(P)
    valid = np.ones(len(Lt), bool) if ignore is None else ~ignore
    rep = dict(all=boundary_match(E, Lt, Lp, valid))
    rep["all"]["region_acc_renamed"], rep["all"]["label_acc"] = region_accuracy(P.area, Lt, Lp, valid)
    if zone is not None:
        z = np.asarray(zone, float).reshape(3, 2)
        fz = ((P.cent >= z[:, 0]) & (P.cent <= z[:, 1])).all(1)
        ez = fz[E.fa] & fz[E.fb]
        rep["face"] = boundary_match(E, Lt, Lp, valid, ez); rep["body"] = boundary_match(E, Lt, Lp, valid, ~ez)
        rep["face"]["region_acc_renamed"], rep["face"]["label_acc"] = region_accuracy(P.area, Lt, Lp, valid & fz)
        rep["body"]["region_acc_renamed"], rep["body"]["label_acc"] = region_accuracy(P.area, Lt, Lp, valid & ~fz)
    return rep


def line(tag, r):
    return (f"{tag:6s} edges {r['truth_len_mm']:7.0f} mm accepted / {r['pred_len_mm']:7.0f} mm here | F@0.2 {r['F@0.2']:.3f} "
            f"(R {r['recall@0.2']:.3f} P {r['precision@0.2']:.3f}) | F@0.4 {r['F@0.4']:.3f} | F@0.8 {r['F@0.8']:.3f} | missing "
            f"{r['missing_mm@0.4']:6.0f} mm, extra {r['extra_mm@0.4']:6.0f} mm | regions {r.get('region_acc_renamed', 0):.3f}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("truth"); ap.add_argument("pred"); ap.add_argument("--zone"); ap.add_argument("--json"); ap.add_argument("--name")
    a = ap.parse_args(argv)
    P = CP.load_part(a.truth)
    Lp = np.load(a.pred)["l"].astype(np.int64)
    if len(Lp) != len(P.L):
        sys.exit(f"edge_score: {a.pred} has {len(Lp)} faces, {a.truth} has {len(P.L)}: not the same mesh")
    ign = P.extra["ignore"].astype(bool) if "ignore" in P.extra else None
    zone = [float(x) for x in a.zone.split(",")] if a.zone else None
    rep = score(P, P.L, Lp, ign, zone)
    rep["name"] = a.name or Path(a.pred).stem; rep["faces"] = int(len(P.L))
    for k in ("all", "face", "body"):
        if k in rep:
            print(f"{rep['name']:14s} " + line(k, rep[k]))
    if a.json:
        Path(a.json).write_text(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

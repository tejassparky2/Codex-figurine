"""edge_model.py: LEARN where accepted colour edges run, from every accepted figurine (experimental).

The first-pass graph cut (scripts/auto/auto_colour.py) pays edge length x a hand-made crease factor.  Kill tests on
2026-12-15: only 27-61 % of the accepted edge length lies on a crease, and generic clay signals barely mark the
accepted face features.  So instead of a hand-made factor this learns P(an accepted colour edge passes here) per mesh
edge from clay AND texture cues around it, leave-one-figurine-out, and hands 1 - P to the cut as the edge price.

Per mesh edge (two faces a, b) the features are colour-NAME free:
  clay     dihedral (raw, and of normals smoothed 1x / 3x), convex flag, edge length, centroid distance
  texture  Lab step between the two faces, raw and after heat-smoothing the texture over 0.15 / 0.4 / 1.0 mm
           (per mm), the same step relative to its neighbourhood mean (is this THE ridge of a texture edge?), and
           whether the nearest palette colour differs across the edge (raw / 0.15 / 0.4 mm)
  context  height in the figure (0..1), local triangle size

usage:
  python scripts/ml/edge_model.py rows  CACHE WORK [--only a,b]       # sample training rows per figurine -> WORK/rows/
  python scripts/ml/edge_model.py lofo  CACHE WORK                    # leave-one-group-out models + AUC table
  python scripts/ml/edge_model.py fit   CACHE WORK OUT.txt            # one model on everything (for NEW figurines)
  python scripts/ml/edge_model.py apply MODEL.txt IN.npz OUT.npy --palette "skin=#..,.."   # P per face-adjacency edge
Import: edge_features(V, F, rgb, hexes) -> X, (fa, fb, ev);  predict(model_path, ...) -> p per edge.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import cg
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "qa"))
import colorspace  # noqa: E402
import meshops  # noqa: E402

COLS = ["dih_raw", "dih_sm1", "dih_sm3", "convex", "el", "dc",
        "tex_step_raw", "tex_grad_015", "tex_grad_04", "tex_grad_10", "ridge_015", "ridge_04", "ridge_10",
        "dL_04", "dab_04", "pal_diff_raw", "pal_diff_015", "pal_diff_04", "height", "tri"]


def hex_lab(h):
    h = h.lstrip("#")
    return colorspace.srgb_to_lab(np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)]], np.uint8)).astype(float)[0]


def _smooth_normals(nrm, area, fa, fb, n, it):
    W = sparse.coo_matrix((np.r_[area[fb], area[fa]], (np.r_[fa, fb], np.r_[fb, fa])), shape=(n, n)).tocsr()
    x = nrm.copy()
    for _ in range(it):
        x = x * area[:, None] + W @ x
        x /= np.maximum(np.linalg.norm(x, axis=1), 1e-12)[:, None]
    return x


def edge_features(V, F, rgb, hexes, luma=0.5, log=lambda m: None):
    t0 = time.time()
    V = np.asarray(V, np.float64); F = np.asarray(F, np.int64); n = len(F)
    nrm, area = meshops.face_normals_areas(V, F)
    C = V[F].mean(1)
    fa, fb, ev = meshops.face_adjacency(F, len(V))
    el = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
    dc = np.linalg.norm(C[fa] - C[fb], axis=1) + 1e-9
    ang = lambda N: np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", N[fa], N[fb]), -1, 1)))
    X = np.zeros((len(fa), len(COLS)), np.float32)
    X[:, 0] = ang(nrm)
    X[:, 1] = ang(_smooth_normals(nrm, area, fa, fb, n, 1)); X[:, 2] = ang(_smooth_normals(nrm, area, fa, fb, n, 3))
    X[:, 3] = np.einsum("ij,ij->i", C[fb] - C[fa], nrm[fa]) < 0
    X[:, 4] = el; X[:, 5] = dc
    lab = colorspace.srgb_to_lab(np.clip(rgb, 0, 255).astype(np.uint8)).astype(np.float64)
    feat = lab.copy(); feat[:, 0] *= luma
    pal = np.array([hex_lab(h) for h in hexes]); pal[:, 0] *= luma
    nearest = lambda f: ((f[:, None, :] - pal[None]) ** 2).sum(2).argmin(1) if len(f) < 4_000_000 else \
        np.concatenate([((f[i:i + 1_000_000, None, :] - pal[None]) ** 2).sum(2).argmin(1) for i in range(0, len(f), 1_000_000)])
    X[:, 6] = np.linalg.norm(feat[fa] - feat[fb], axis=1)
    p0 = nearest(feat); X[:, 15] = p0[fa] != p0[fb]
    wl = el / dc
    Lap = sparse.coo_matrix((np.r_[wl, wl, -wl, -wl], (np.r_[fa, fb, fa, fb], np.r_[fa, fb, fb, fa])), shape=(n, n)).tocsr()
    Am = sparse.diags(area + 1e-12)
    log(f"  clay features {time.time() - t0:.0f} s")
    for j, s in enumerate((0.15, 0.4, 1.0)):
        M = (Am + (s ** 2 / 2.0) * Lap).tocsr()
        S = np.stack([cg(M, area * feat[:, k], x0=feat[:, k], maxiter=60, rtol=1e-4)[0] for k in range(3)], 1)
        g = np.linalg.norm(S[fa] - S[fb], axis=1) / dc
        X[:, 7 + j] = g
        # ridge: the step here relative to the mean step of the two faces' edges (heat-smoothed over the same scale)
        gf = np.zeros(n); cnt = np.zeros(n)
        np.add.at(gf, fa, g * el); np.add.at(gf, fb, g * el); np.add.at(cnt, fa, el); np.add.at(cnt, fb, el)
        gf /= np.maximum(cnt, 1e-9)
        gm = cg(M, area * gf, x0=gf, maxiter=60, rtol=1e-4)[0]
        X[:, 10 + j] = g / np.maximum((gm[fa] + gm[fb]) / 2, 1e-3)
        if s == 0.4:
            X[:, 13] = np.abs(S[fa, 0] - S[fb, 0]) / dc; X[:, 14] = np.linalg.norm(S[fa, 1:] - S[fb, 1:], axis=1) / dc
        if s in (0.15, 0.4):
            ps = nearest(S); X[:, 16 + (s == 0.4)] = ps[fa] != ps[fb]
        log(f"  texture scale {s} mm {time.time() - t0:.0f} s")
    z0, z1 = V[:, 2].min(), V[:, 2].max()
    X[:, 18] = ((C[fa, 2] + C[fb, 2]) / 2 - z0) / max(z1 - z0, 1e-9)
    X[:, 19] = np.sqrt((area[fa] + area[fb]) / 2)
    return X, (fa, fb, ev, el, C)


def sample_rows(X, geo, Lt, ignore, n_neg=250_000, n_pos=150_000, seed=0):
    fa, fb, ev, el, C = geo
    rng = np.random.default_rng(seed)
    ok = ~(ignore[fa] | ignore[fb])
    pos = np.flatnonzero(ok & (Lt[fa] != Lt[fb]))
    mid = (C[fa] + C[fb]) / 2
    d = cKDTree(mid[pos]).query(mid, distance_upper_bound=1.5)[0] if len(pos) else np.full(len(fa), np.inf)
    neg_all = ok & (Lt[fa] == Lt[fb]) & (d > 0.15)
    hard = np.flatnonzero(neg_all & np.isfinite(d)); easy = np.flatnonzero(neg_all & ~np.isfinite(d))
    pick = lambda a, k: a if len(a) <= k else rng.choice(a, k, replace=False)
    p = pick(pos, n_pos); h = pick(hard, n_neg // 2); e = pick(easy, n_neg // 2)
    idx = np.r_[p, h, e]
    y = np.r_[np.ones(len(p)), np.zeros(len(h) + len(e))].astype(np.int8)
    # weights: each sampled row stands for edge LENGTH of its stratum
    w = np.r_[np.full(len(p), el[pos].sum() / max(len(p), 1)), np.full(len(h), el[hard].sum() / max(len(h), 1)),
              np.full(len(e), el[easy].sum() / max(len(e), 1))]
    return X[idx], y, w.astype(np.float32), np.r_[np.zeros(len(p)), np.ones(len(h)), np.full(len(e), 2)].astype(np.int8)


def cmd_rows(a):
    cache, work = Path(a.cache), Path(a.work); (work / "rows").mkdir(parents=True, exist_ok=True)
    for p in sorted(cache.glob("*.npz")):
        n = p.stem
        if (a.only and n not in a.only.split(",")) or (work / "rows" / f"{n}.npz").exists():
            continue
        meta = json.loads((cache / f"{n}.json").read_text())
        z = np.load(p); t0 = time.time()
        X, geo = edge_features(z["v"], z["f"], z["frgb"], meta["hexes"], log=lambda m: print(m, flush=True))
        ign = z["ignore"].astype(bool) if "ignore" in z.files else np.zeros(len(z["f"]), bool)
        Xs, y, w, kind = sample_rows(X, geo, z["l"].astype(np.int64), ign)
        np.savez_compressed(work / "rows" / f"{n}.npz", X=Xs, y=y, w=w, kind=kind)
        print(f"{n}: {len(geo[0])} edges, sampled {len(y)} ({int(y.sum())} on an accepted edge), {time.time() - t0:.0f} s", flush=True)
        del X, geo, z
    return 0


def _load_rows(work, cache):
    out = {}
    for p in sorted((Path(work) / "rows").glob("*.npz")):
        z = np.load(p); g = json.loads((Path(cache) / f"{p.stem}.json").read_text()).get("group", p.stem)
        out[p.stem] = dict(X=z["X"], y=z["y"], w=z["w"], kind=z["kind"], group=g)
    return out


def _fit(X, y, w, rounds=300):
    import lightgbm as lgb
    return lgb.train(dict(objective="binary", learning_rate=0.08, num_leaves=63, min_data_in_leaf=200, feature_fraction=0.8,
                          bagging_fraction=0.8, bagging_freq=1, lambda_l2=1.0, verbose=-1, num_threads=0),
                     lgb.Dataset(X, y, weight=w, feature_name=COLS), num_boost_round=rounds)


def _auc(s, y, w):
    o = np.argsort(s); y, w = y[o], w[o]
    cn = np.cumsum(w * (1 - y))
    return float((w * y * cn).sum() / max((w * y).sum() * (w * (1 - y)).sum(), 1e-12))


def _norm_w(d):
    """every figurine counts the same; positives and negatives count the same inside a figurine."""
    w = d["w"].astype(np.float64).copy(); y = d["y"]
    w[y == 1] /= w[y == 1].sum(); w[y == 0] /= w[y == 0].sum()
    return w


def cmd_lofo(a):
    rows = _load_rows(a.work, a.cache); groups = sorted({d["group"] for d in rows.values()})
    out = Path(a.work) / "lofo"; out.mkdir(exist_ok=True)
    res = {}
    for g in groups:
        tr = [n for n, d in rows.items() if d["group"] != g and n not in a.exclude.split(",")]
        te = [n for n, d in rows.items() if d["group"] == g]
        b = _fit(np.concatenate([rows[n]["X"] for n in tr]), np.concatenate([rows[n]["y"] for n in tr]),
                 np.concatenate([_norm_w(rows[n]) for n in tr]))
        b.save_model(str(out / f"edge_{g}.txt"))
        for n in te:
            d = rows[n]; s = b.predict(d["X"]); hard = d["kind"] != 2
            res[n] = dict(auc=_auc(s, d["y"], d["w"]), auc_hard=_auc(s[hard], d["y"][hard], d["w"][hard]),
                          base_dih=_auc(d["X"][hard, 1], d["y"][hard], d["w"][hard]),
                          base_tex=_auc(d["X"][hard, 8], d["y"][hard], d["w"][hard]))
            print(f"{n:12s} AUC {res[n]['auc']:.3f} | near edges only (0.15-1.5 mm) {res[n]['auc_hard']:.3f} | baselines there: "
                  f"smoothed dihedral {res[n]['base_dih']:.3f}, texture step 0.4 mm {res[n]['base_tex']:.3f}", flush=True)
        if g == groups[0]:
            imp = sorted(zip(b.feature_importance("gain"), COLS), reverse=True)
            print("  gain:", ", ".join(f"{c} {100 * v / sum(i for i, _ in imp):.0f}%" for v, c in imp[:8]))
    (out / "lofo.json").write_text(json.dumps(res, indent=1))
    print(f"mean AUC near edges {np.mean([r['auc_hard'] for r in res.values()]):.3f} (dihedral {np.mean([r['base_dih'] for r in res.values()]):.3f}, "
          f"texture {np.mean([r['base_tex'] for r in res.values()]):.3f})")
    return 0


def cmd_fit(a):
    rows = _load_rows(a.work, a.cache)
    use = [n for n in rows if n not in a.exclude.split(",")]
    b = _fit(np.concatenate([rows[n]["X"] for n in use]), np.concatenate([rows[n]["y"] for n in use]),
             np.concatenate([_norm_w(rows[n]) for n in use]))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True); b.save_model(a.out)
    print(f"{a.out}: {len(use)} figurines"); return 0


def predict(model_path, V, F, rgb, hexes, log=lambda m: None):
    import lightgbm as lgb
    X, geo = edge_features(V, F, rgb, hexes, log=log)
    b = lgb.Booster(model_file=str(model_path))
    p = np.concatenate([b.predict(X[i:i + 2_000_000]) for i in range(0, len(X), 2_000_000)])
    return p, geo


def cmd_apply(a):
    from qa_az.core import Palette
    z = np.load(a.inp); pl = Palette.parse(a.palette)
    rgb = z["rgb"] if "rgb" in z.files else z["frgb"]
    p, _ = predict(a.model, z["v"], z["f"], rgb, list(pl.hexes), log=lambda m: print(m, flush=True))
    np.save(a.out, p.astype(np.float32)); return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    for m in ("rows", "lofo"):
        s = sub.add_parser(m); s.add_argument("cache"); s.add_argument("work"); s.add_argument("--only"); s.add_argument("--exclude", default="teal_bust")
    s = sub.add_parser("fit"); s.add_argument("cache"); s.add_argument("work"); s.add_argument("out"); s.add_argument("--exclude", default="teal_bust")
    s = sub.add_parser("apply"); s.add_argument("model"); s.add_argument("inp"); s.add_argument("out"); s.add_argument("--palette", required=True)
    a = ap.parse_args(argv)
    return dict(rows=cmd_rows, lofo=cmd_lofo, fit=cmd_fit, apply=cmd_apply)[a.mode](a)


if __name__ == "__main__":
    sys.exit(main())

"""Learned per-face colour model: P(label k | texture, clay) for ANY palette.

The art / texture says WHICH colour, the clay says WHERE the edge is (owner 2026-12-14).  Palettes differ per job, so
the model never predicts "label 3": it scores (face, candidate colour) pairs.  Each row = the face's own features
(features.FACE_NAMES: texture at 3 scales, normals, curvature, crease distance, AO, height) + the candidate's
features (Lab distance from the face / its 0.6 / 2 mm neighbourhood to the candidate's palette hex and to its
prototype learnt on THIS texture, rank and margin among the job's colours, signed L/a/b offsets, the candidate's own
Lab, its texture share, the share of the 0.6 / 2 mm neighbourhood the texture snaps to it).  A LightGBM binary model
scores each pair; a per-face softmax gives probabilities; auto_colour.py turns -log p into the graph-cut unary
(pairwise unchanged: cheap on clay creases, dear on smooth surface).
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

# LightGBM threads: owner 2026-12-15 "use the full PC", 10 of 12 (was 6 while other jobs ran); ML_THREADS overrides
NJ = int(__import__("os").environ.get("ML_THREADS", 10))

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "scripts" / "auto")); sys.path.insert(0, str(ROOT))
from ml import features as FT  # noqa: E402

MODEL_DIR = ROOT / "scripts" / "ml" / "models"
CAND_NAMES = ["d_pal", "d_proto", "d_proto_m06", "d_proto_m20", "margin", "rank", "softp", "dL", "da", "db",
              "pal_L", "pal_a", "pal_b", "pal_C", "proto_L", "proto_C", "share", "vote06", "vote20", "K", "style"]
STYLES = {"pixar": 0, "semi_real": 1, "statue": 2, "anime": 3}      # JOB.yaml style (anime = sculpted anime eyes)
FEAT_NAMES = list(FT.FACE_NAMES) + CAND_NAMES


def hex_lab(h):
    import colorspace
    h = h.lstrip("#")
    rgb = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)]], np.uint8)
    return colorspace.srgb_to_lab(rgb).astype(float)[0]


class Ctx:
    """everything per model that the candidate rows need (computed once)."""

    def __init__(self, V, F, rgb, hexes, allowed_l=None, luma=0.5, ao=True, log=print, lab=None, style="pixar"):
        self.style = STYLES.get(style, 0) if isinstance(style, str) else int(style)
        import colorspace
        import auto_colour as AC
        t0 = time.time()
        self.M = FT.Mesh(V, F)
        n = self.M.n
        self.lab = (np.asarray(lab, np.float64) if lab is not None else
                    colorspace.srgb_to_lab(np.clip(rgb, 0, 255).astype(np.uint8)).astype(np.float64))
        self.G = FT.face_features(self.M, self.lab, ao=ao, log=log)
        self.K = len(hexes)
        self.allowed_l = list(range(self.K)) if allowed_l is None else list(allowed_l)
        self.luma = luma
        self.pal = np.array([hex_lab(h) for h in hexes])
        feat = self.lab.copy(); feat[:, 0] *= luma
        cen, share = AC.learn_protos(feat, np.ones(n, bool), self.pal[self.allowed_l] * [luma, 1, 1], luma)
        self.proto = self.pal.copy()
        self.share = np.zeros(self.K)
        for i, k in enumerate(self.allowed_l):
            self.proto[k] = cen[i] / [luma, 1, 1]; self.share[k] = share[i]
        # texture snap (nearest prototype or palette colour) -> neighbourhood votes per candidate
        D = np.full((n, self.K), np.inf)
        for k in self.allowed_l:
            D[:, k] = np.minimum(self._d(self.lab, self.proto[k]), self._d(self.lab, self.pal[k]))
        snap = D.argmin(1)
        oh = np.zeros((n, len(self.allowed_l)), np.float32)
        oh[np.arange(n), np.searchsorted(self.allowed_l, snap)] = 1
        self.vote = {}
        for s, key in ((0.6, "06"), (2.0, "20")):
            v = np.zeros((n, self.K), np.float16)
            v[:, self.allowed_l] = FT.voxel_pool(self.M.cent, oh, self.M.area, s).astype(np.float16)
            self.vote[key] = v
        log(f"    context ready {time.time() - t0:.0f} s")

    def _d(self, lab, ref):
        d = lab - ref
        d[..., 0] *= self.luma
        return np.sqrt((d ** 2).sum(-1))

    def rows(self, idx):
        """candidate rows for faces idx: X (len(idx) * Ka, nfeat) float32, face (index into idx), cand label."""
        idx = np.asarray(idx)
        Ka = len(self.allowed_l); m = len(idx)
        G = self.G[idx]
        lab = self.lab[idx]
        m06 = G[:, 3:6].astype(np.float64); m20 = G[:, 6:9].astype(np.float64)
        dp = np.stack([self._d(lab, self.proto[k]) for k in self.allowed_l], 1)
        dmin = dp.min(1, keepdims=True)
        rank = dp.argsort(1).argsort(1)
        sp = np.exp(-(dp - dmin) / 8.0); sp /= sp.sum(1, keepdims=True)
        X = np.empty((m, Ka, len(FEAT_NAMES)), np.float32)
        X[:, :, :len(FT.FACE_NAMES)] = G[:, None, :]
        o = len(FT.FACE_NAMES)
        for j, k in enumerate(self.allowed_l):
            pk, pr = self.pal[k], self.proto[k]
            c = [self._d(lab, pk), dp[:, j], self._d(m06, pr), self._d(m20, pr), dp[:, j] - dmin[:, 0], rank[:, j], sp[:, j],
                 lab[:, 0] - pr[0], lab[:, 1] - pr[1], lab[:, 2] - pr[2],
                 np.full(m, pk[0]), np.full(m, pk[1]), np.full(m, pk[2]), np.full(m, np.hypot(pk[1], pk[2])),
                 np.full(m, pr[0]), np.full(m, np.hypot(pr[1], pr[2])), np.full(m, self.share[k]),
                 self.vote["06"][idx, k], self.vote["20"][idx, k], np.full(m, Ka), np.full(m, getattr(self, "style", 0))]
            X[:, j, o:] = np.stack(c, 1)
        face = np.repeat(np.arange(m), Ka)
        cand = np.tile(np.array(self.allowed_l), m)
        return X.reshape(m * Ka, -1), face, cand


def softmax_rows(score, m, Ka):
    s = score.reshape(m, Ka)
    s = s - s.max(1, keepdims=True)
    e = np.exp(s)
    return e / e.sum(1, keepdims=True)


def predict_ctx(booster, ctx, chunk=100_000):
    """(n, K) probabilities (0 for labels outside allowed_l)."""
    n = ctx.M.n; Ka = len(ctx.allowed_l)
    P = np.zeros((n, ctx.K), np.float32)
    for i in range(0, n, chunk):
        idx = np.arange(i, min(n, i + chunk))
        X, _, _ = ctx.rows(idx)
        if booster.num_feature() == X.shape[1] - 1:            # a model trained before the style column
            X = X[:, :-1]
        raw = booster.predict(X, raw_score=True, num_threads=NJ)
        P[np.ix_(idx, ctx.allowed_l)] = softmax_rows(raw, len(idx), Ka)
    return P


def unary_from_proba(P, area, scale=10.0, floor=1e-4):
    return scale * -np.log(np.maximum(P, floor)) * area[:, None]


def load(path=None):
    import lightgbm as lgb
    p = Path(path) if path else MODEL_DIR / "colour_lgbm.txt"
    if not p.exists():
        raise SystemExit(f"no colour model at {p}: train it with python scripts/ml/train.py fit-colour")
    meta = {}
    mp = p.with_suffix(".json")
    if mp.exists():
        meta = json.loads(mp.read_text())
    meta["booster"] = lgb.Booster(model_file=str(p)); meta["path"] = str(p)
    return meta


def predict_proba(mdl, V, F, rgb, hexes, allowed_l=None, luma=0.5, log=print, style="pixar"):
    ctx = Ctx(V, F, rgb, hexes, allowed_l, luma=luma, log=log, style=style)
    return predict_ctx(mdl["booster"], ctx)


# ------------------------------------------------------------------------------------------------ evaluation
def evaluate(M, Lt, Lp, valid, protect=None):
    """area accuracy, boundary distance (mm) both ways, wrong regions (printable >= 0.5 mm2)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    A = M.area
    ok = valid & (Lt == Lp)
    r = dict(acc=float(A[ok].sum() / max(A[valid].sum(), 1e-9)))
    if protect is not None and protect.any():
        v2 = valid & ~protect
        r["acc_undesigned"] = float(A[v2 & (Lt == Lp)].sum() / max(A[v2].sum(), 1e-9))
        r["acc_designed"] = float(A[valid & protect & (Lt == Lp)].sum() / max(A[valid & protect].sum(), 1e-9))
    fa, fb = M.fa, M.fb
    mid = 0.5 * (M.V[M.ev[:, 0]] + M.V[M.ev[:, 1]])
    vv = valid[fa] & valid[fb]
    bt = vv & (Lt[fa] != Lt[fb]); bp = vv & (Lp[fa] != Lp[fb])
    if bt.any() and bp.any():
        d_pt, _ = cKDTree(mid[bt]).query(mid[bp], workers=-1)
        d_tp, _ = cKDTree(mid[bp]).query(mid[bt], workers=-1)
        wp, wt = M.EL[bp], M.EL[bt]
        r.update(bd_pred_mean=float((d_pt * wp).sum() / wp.sum()), bd_pred_p95=float(np.percentile(d_pt, 95)),
                 bd_true_mean=float((d_tp * wt).sum() / wt.sum()), bd_true_p95=float(np.percentile(d_tp, 95)),
                 blen_ratio=float(wp.sum() / wt.sum()))
    wrong = valid & (Lt != Lp)
    m = wrong[fa] & wrong[fb] & (Lp[fa] == Lp[fb])
    n = M.n
    nc, comp = connected_components(coo_matrix((np.ones(m.sum()), (fa[m], fb[m])), shape=(n, n)), directed=False)
    ca = np.bincount(comp[wrong], A[wrong], nc)
    big = ca >= 0.5
    r.update(wrong_mm2=float(A[wrong].sum()), wrong_regions_print=int(big.sum()), wrong_regions_print_mm2=float(ca[big].sum()))
    return r

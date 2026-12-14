"""Learned ranking of scripts/qa/wrong_colour.py findings: P(real fault | finding).

Trained on findings the detector already produces on models with TRUTH (the owner's own repaint, rejected -> fixed
rounds, saint r1 -> r2 hand/hood fixes; accepted rounds give negatives).  Features per finding:
  * the detector's own numbers: check type, area (log), printable / gate / hidden, severity, openness, front
    visibility, checks agreeing, width / length / share / crease share / reference agreement when present, and the
    finding's severity and area percentile within its model;
  * the clay at the finding (scripts/ml/features.py, area-mean over its faces): AO, normal coherence, offsets, crease
    distances, dihedrals, height;
  * the learned COLOUR model's disagreement (needs a texture): mean 1 - P(current label), mean best other P, and the
    share of the finding's faces whose most likely label differs.  NaN without a texture (LightGBM handles it).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

# LightGBM threads: owner 2026-12-15 "use the full PC", 10 of 12 (was 6 while other jobs ran); ML_THREADS overrides
NJ = int(__import__("os").environ.get("ML_THREADS", 10))

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT))
from ml import features as FT  # noqa: E402

MODEL_DIR = ROOT / "scripts" / "ml" / "models"
CHECKS = ["island", "strand", "halo", "band", "texture", "jagged", "art"]
GEO = ["ao", "coh06", "coh20", "off06", "off20", "dcr25", "dcr50", "dih_cvx", "dih_ccv", "zrel", "L_sd06", "C_sd06"]
NUM = ["mm2_log", "printable", "gate", "hidden", "declared", "severity", "openness", "front", "checks_agree", "width",
       "length", "share_of_piece", "inner_on_crease", "ref_agree", "radius", "nfaces_log", "sev_pct", "mm2_pct"]
COL = ["col_dis", "col_alt", "col_flip", "col_dis_max"]
NAMES = ["is_" + c for c in CHECKS] + NUM + ["g_" + g for g in GEO] + COL


def finding_matrix(findings, area, G=None, Pcol=None, L=None):
    """(len(findings), len(NAMES)) float32 from wrong_colour finding dicts (with `_faces`)."""
    n = len(findings)
    X = np.full((n, len(NAMES)), np.nan, np.float32)
    if not n:
        return X
    sev = np.array([f.get("severity", 0.0) for f in findings]); mm = np.array([f.get("mm2", 0.0) for f in findings])
    sp = sev.argsort().argsort() / max(n - 1, 1); mp = mm.argsort().argsort() / max(n - 1, 1)
    gi = [FT.FACE_NAMES.index(g) for g in GEO]
    for i, f in enumerate(findings):
        row = {}
        for c in CHECKS:
            row["is_" + c] = float(f["check"] == c)
        row.update(mm2_log=np.log10(max(f.get("mm2", 0.0), 1e-4)), printable=float(f.get("printable", False)),
                   gate=float(bool(f.get("gate"))), hidden=float(bool(f.get("hidden"))), declared=float(bool(f.get("declared"))),
                   severity=f.get("severity", np.nan), openness=f.get("openness", np.nan), front=f.get("front", np.nan),
                   checks_agree=f.get("checks_agree", np.nan), width=f.get("width", np.nan), length=f.get("length", np.nan),
                   share_of_piece=f.get("share_of_piece", np.nan), inner_on_crease=f.get("inner_on_crease", np.nan),
                   ref_agree=f.get("ref_agree", np.nan), radius=f.get("radius", np.nan), sev_pct=sp[i], mm2_pct=mp[i])
        ff = f.get("_faces")
        if ff is not None and len(ff):
            ff = np.asarray(ff, np.int64)
            w = area[ff]; ws = max(w.sum(), 1e-15)
            row["nfaces_log"] = np.log10(len(ff))
            if G is not None:
                gm = (G[ff][:, gi].astype(np.float64) * w[:, None]).sum(0) / ws
                for g, v in zip(GEO, gm):
                    row["g_" + g] = v
            if Pcol is not None and L is not None:
                Lf = L[ff]; ok = Lf < Pcol.shape[1]             # a label outside the colour model's palette: NaN
                pl = np.where(ok, Pcol[ff, np.minimum(Lf, Pcol.shape[1] - 1)], np.nan).astype(np.float64)
                po = Pcol[ff].astype(np.float64).copy(); po[np.flatnonzero(ok), Lf[ok]] = -1
                row.update(col_dis=float(((1 - pl) * w).sum() / ws), col_alt=float((po.max(1) * w).sum() / ws),
                           col_flip=float((w * (Pcol[ff].argmax(1) != L[ff])).sum() / ws), col_dis_max=float((1 - pl).max()))
        for k, v in row.items():
            X[i, NAMES.index(k)] = np.nan if v is None else v
    return X


def load(path=None):
    import lightgbm as lgb
    p = Path(path) if path else MODEL_DIR / "fault_lgbm.txt"
    if not p.exists():
        raise SystemExit(f"no fault ranker at {p}: train it with python scripts/ml/train.py fit-fault")
    meta = json.loads(p.with_suffix(".json").read_text()) if p.with_suffix(".json").exists() else {}
    meta["booster"] = lgb.Booster(model_file=str(p)); meta["path"] = str(p)
    return meta


def score(mdl, X):
    return mdl["booster"].predict(X, num_threads=NJ)

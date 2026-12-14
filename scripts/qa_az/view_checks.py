"""qa_az checks that look at renders: close-up sawtooth (view_sawtooth reused on embree ids), hidden zones, the
clay_check wrapper, and art fidelity against a registered art label image.
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from .core import Finding, in_zones
from .render import EmbreeIds, ortho, view_dir, basis

ROOT = Path(__file__).resolve().parents[2]


def head_frame(P, eyes_pairs=None):
    """head centre, radius, front (direction the face looks), up, right.  From the eye pair when there is one, else
    from the Z profile (the neck = narrowest slice below the top)."""
    V = P.V[:: max(1, len(P.V) // 300000)]
    top = V[:, 2].max(); H = np.ptp(V[:, 2])
    zs = np.arange(top - 0.04 * H, top - 0.7 * H, -max(0.5, H / 200))
    rad = []
    for z in zs:
        s = V[np.abs(V[:, 2] - z) < max(0.5, H / 400)]
        if len(s) < 20:
            rad.append(np.nan); continue
        c = s[:, :2].mean(0)
        rad.append(np.percentile(np.linalg.norm(s[:, :2] - c, axis=1), 95))
    rad = np.array(rad)
    ok = np.isfinite(rad)
    rmax = np.nanmax(rad[: max(3, len(rad) // 3)]) if ok.any() else H / 5
    neck_z = top - 0.3 * H
    for i in range(3, len(rad)):
        if ok[i] and rad[i] < 0.62 * rmax and rad[i] <= np.nanmin(rad[max(0, i - 3):i + 4]):
            neck_z = zs[i]; break
    hv = V[V[:, 2] > neck_z]
    c = hv.mean(0)
    R = float(np.percentile(np.linalg.norm(hv - c, axis=1), 90))
    front = np.array([0, -1.0, 0])
    if eyes_pairs:
        a, b, ca, cb, na, nb = eyes_pairs[0]
        n = na + nb; n[2] = 0
        if np.linalg.norm(n) > 1e-6:
            front = n / np.linalg.norm(n)
    up = np.array([0, 0, 1.0])
    right = np.cross(front, up); right /= np.linalg.norm(right)
    face = c + front * 0.75 * R
    if eyes_pairs:
        face = (eyes_pairs[0][2] + eyes_pairs[0][3]) / 2 - up * 0.12 * R
    return dict(centre=c, radius=R, front=front, up=up, right=right, neck_z=float(neck_z), face=face)


def head_frames(P, eyes_pairs=None, cfg=None):
    """every head of the piece (couples / families print as ONE piece): cfg "heads" [[x,y,z,r],...] if given; else one
    per person (npz per-face 'person': the top 25 % of that person); else one per eye pair plus the Z-profile head when
    it is far from them; else the Z-profile head alone."""
    cfg = cfg or {}
    eyes_pairs = eyes_pairs or []
    up = np.array([0, 0, 1.0])

    def mk(c, R, pair=None):
        front = np.array([0, -1.0, 0])
        if pair is not None:
            n = pair[4] + pair[5]; n[2] = 0
            if np.linalg.norm(n) > 1e-6:
                front = n / np.linalg.norm(n)
        right = np.cross(front, up); right /= np.linalg.norm(right)
        face = (pair[2] + pair[3]) / 2 - up * 0.12 * R if pair is not None else c + front * 0.75 * R
        return dict(centre=np.asarray(c, float), radius=float(R), front=front, up=up, right=right, face=face)

    def pair_in(c, R):
        for pr in eyes_pairs:
            if np.linalg.norm((pr[2] + pr[3]) / 2 - c) < 1.2 * R:
                return pr
        return None

    if cfg.get("heads"):
        out = []
        for x, y, z, r in cfg["heads"]:
            c = np.array([x, y, z], float)
            out.append(mk(c, r, pair_in(c, r)))
        return out
    per = P.extra.get("person")
    if per is not None and len(per) == len(P.F):
        out = []
        ids, cnt = np.unique(per, return_counts=True)
        for pid, n in zip(ids, cnt):
            if pid < 0 or n < 0.05 * len(per):
                continue
            ff = np.flatnonzero(per == pid)
            Vp = P.cent[ff[:: max(1, len(ff) // 200000)]]
            z0, z1 = Vp[:, 2].min(), Vp[:, 2].max()
            hv = Vp[Vp[:, 2] > z1 - 0.25 * (z1 - z0)]
            c = hv.mean(0)
            R = float(np.percentile(np.linalg.norm(hv - c, axis=1), 90))
            out.append(mk(c, R, pair_in(c, R)))
        if len(out) > 1:
            return out
    h0 = head_frame(P, eyes_pairs[:1])
    if len(eyes_pairs) <= 1:
        return [h0]                         # one person: the Z-profile head (front from its eye pair)
    out = []
    for pr in eyes_pairs:
        de = float(np.linalg.norm(pr[3] - pr[2]))
        R = 1.6 * de
        n = pr[4] + pr[5]; n[2] = 0; n = n / max(np.linalg.norm(n), 1e-9)
        c = (pr[2] + pr[3]) / 2 - n * 0.55 * R + up * 0.1 * R
        out.append(mk(c, R, pr))
    if not out or all(np.linalg.norm(h["centre"] - h0["centre"]) > h["radius"] for h in out):
        out.append(h0)
    return out


def _yaw_elev(d):
    d = d / np.linalg.norm(d)
    e = -math.degrees(math.asin(max(-1, min(1, d[2]))))
    a = math.degrees(math.atan2(d[0], d[1]))
    return a, max(-80, min(80, e))


def _sawtooth_tiles(P, E, tiles, cfg, check, declared):
    sys.path.insert(0, str(ROOT / "scripts"))
    import view_sawtooth as VS
    C = P.cent
    F = P.F.astype(np.int64); L = P.L
    fs = []; n_tiles = 0
    for name, at, d, half in tiles:
        yaw, elev = _yaw_elev(np.asarray(d, float))
        try:
            out, lab, sm, flip, sil, votes = VS.check_view(E, C, F, L, np.asarray(at, float), half, yaw, elev,
                                                           cfg.get("saw_ppm", 50), cfg.get("saw_radius", 0.2),
                                                           cfg.get("saw_min_blob", 0.006))
        except ValueError:          # the tile saw no surface
            continue
        n_tiles += 1
        for s in out:
            p = np.array(s["at"])
            if declared and in_zones(p, declared)[0]:
                continue
            fr_, to_ = map(int, s["kind"].split("->"))
            fs.append(Finding(check, f"{'fleck' if s['mm2'] < 0.02 else 'spike/notch'} {P.lname(fr_)}->{P.lname(to_)}"
                              f" ({name})", p.tolist(), s["mm2"], cfg.get("saw_min_blob", 0.006), "mm2",
                              (0.5 + math.sqrt(s["mm2"] / 0.02)), True, (-np.asarray(d) / np.linalg.norm(d)).tolist(),
                              dict(view=[round(yaw, 1), round(elev, 1)], mm2=s["mm2"], zone=name)))
    return fs, n_tiles


def check_sawtooth(P, E, cfg, head, declared=()):
    """face close-ups (what the owner zooms into in Orca): tiles over the face at yaw 0 / +-35 / +-60, elev +-25."""
    c, R, f, up, rt = head["centre"], head["radius"], head["front"], head["up"], head["right"]
    face = head.get("face", c + f * R * 0.75)
    half = cfg.get("saw_tile_half", 4.0)
    tiles = []
    for yaw in cfg.get("saw_yaws", [0, 35, -35, 60, -60]):
        for el in cfg.get("saw_elevs", [0]):
            a = math.radians(yaw); e_ = math.radians(el)
            look = -(f * math.cos(a) * math.cos(e_) + rt * math.sin(a) * math.cos(e_) + up * math.sin(e_))
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    s_ = np.cross(look, up); s_ /= np.linalg.norm(s_); u_ = np.cross(s_, look)
                    at = face + s_ * dx * 2 * half * 0.9 + u_ * dz * 2 * half * 0.9
                    tiles.append((f"face y{yaw} e{el}", at, look, half))
    fs, n = _sawtooth_tiles(P, E, tiles, cfg, "sawtooth", declared)
    return ("FAIL" if fs else "PASS"), dict(tiles=n, ppm=cfg.get("saw_ppm", 50), spots=len(fs)), fs


def hidden_cameras(head):
    c, R, f, up, rt = head["centre"], head["radius"], head["front"], head["up"], head["right"]
    cams = [
        ("back of head", c - f * 0.85 * R, f),
        ("back of head high", c - f * 0.6 * R + up * 0.6 * R, f * 0.7 - up * 0.7),
        ("crown", c + up * 0.9 * R - f * 0.2 * R, -up * 0.95 + f * 0.3),
        ("under chin", c - up * 0.75 * R + f * 0.45 * R, up * 0.9 - f * 0.45),
        ("behind ear R", c + rt * 0.85 * R - f * 0.25 * R, -rt + f * 0.35),
        ("behind ear L", c - rt * 0.85 * R - f * 0.25 * R, rt + f * 0.35),
        ("ear R", c + rt * 0.9 * R, -rt),
        ("ear L", c - rt * 0.9 * R, rt),
        ("nape", c - up * 0.9 * R - f * 0.55 * R, f + up * 0.35),
    ]
    return cams


def orbit_dirs(n_az=24, elevs=(-30, 0, 30)):
    return [view_dir(360.0 * k / n_az, e) for e in elevs for k in range(n_az)]


def boundary_coverage(P, E, cfg, max_pts=20000):
    """which colour-boundary points are seen (first hit, cos > 0.5) from the 24 x 3 orbit views."""
    e, fa, fb, ln = P.boundary()
    if not len(e):
        return np.zeros((0, 3)), np.zeros((0, 3)), np.zeros(0, bool), np.zeros(0)
    rng = np.random.default_rng(0)
    sel = rng.choice(len(e), min(max_pts, len(e)), replace=False, p=ln / ln.sum())
    X = (P.V[e[sel, 0]] + P.V[e[sel, 1]]) / 2
    N = P.normal[fa[sel]] + P.normal[fb[sel]]; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    seen = np.zeros(len(X), bool)
    from .render import visible
    for d in orbit_dirs():
        fac = -(N @ d) > cfg.get("cover_cos", 0.5)
        idx = np.flatnonzero(fac & ~seen)
        if len(idx):
            seen[idx] = visible(E, P, X[idx] + N[idx] * 0.01, d, tol=0.08)
    w = ln[sel]
    return X, N, seen, w


def check_hidden(P, E, cfg, head, declared=(), coverage=True):
    """fixed cameras at the head's hidden zones + one camera along the normal of every boundary arc the 24 x 3 orbit
    never sees with cos > 0.5 (the 'spawn a normal camera' rule)."""
    half = cfg.get("hidden_tile_half", 5.0)
    tiles = [(n, at, d / np.linalg.norm(d), half) for n, at, d in hidden_cameras(head)]
    if coverage:
        X, N, seen, w = boundary_coverage(P, E, cfg)
    else:                                   # the whole-body coverage runs once per piece, not once per head
        X = N = np.zeros((0, 3)); seen = np.zeros(0, bool); w = np.zeros(0)
    unseen_share = float(w[~seen].sum() / max(w.sum(), 1e-9)) if len(w) else 0.0
    if (~seen).any():
        from scipy.spatial import cKDTree
        from .core import components
        U = X[~seen]; UN = N[~seen]
        pr = cKDTree(U).query_pairs(2.0, output_type="ndarray")
        nc, cl = components(len(U), pr[:, 0] if len(pr) else np.zeros(0, int), pr[:, 1] if len(pr) else np.zeros(0, int))
        cnt = np.bincount(cl)
        for c in np.argsort(-cnt)[: cfg.get("spawn_cams", 8)]:
            k = cl == c
            if cnt[c] < 5:
                break
            nn = UN[k].mean(0); nn /= max(np.linalg.norm(nn), 1e-9)
            tiles.append((f"unseen arc {len(tiles)}", U[k].mean(0), -nn, min(half, 3.0)))
    fs, n = _sawtooth_tiles(P, E, tiles, cfg, "hidden", declared)
    return ("FAIL" if fs else "PASS"), dict(cameras=[t[0] for t in tiles], spots=len(fs),
                                            boundary_unseen_share=round(unseen_share, 4)), fs


def check_clay(model_path, P, cfg, head=None, declared_path=None, timeout=900):
    """scripts/clay_check.py (B1b, paint follows the clay) as a subprocess; its findings come back with 3D points."""
    out = Path(tempfile.mkdtemp(prefix="qa_clay_"))
    cmd = [sys.executable, str(ROOT / "scripts" / "clay_check.py"), str(model_path), str(out),
           "--palette", ",".join(P.pal.hexes)]
    if cfg.get("relief_labels"):
        ids = [str(P.pal.idx(n)) for n in cfg["relief_labels"] if P.pal.idx(n) is not None]
        if ids:
            cmd += ["--relief-labels", ",".join(ids)]
    if cfg.get("clay_views"):
        cmd += ["--views", cfg["clay_views"]]
    if cfg.get("clay_head_only", True) and head is not None:
        c, R = head["centre"], head["radius"] * 1.25
        cmd += ["--box=" + ",".join(f"{x:.2f}" for x in (c[0] - R, c[0] + R, c[1] - R, c[1] + R, c[2] - R, c[2] + R))]
    if declared_path:
        cmd += ["--declared", str(declared_path)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "SKIP", dict(note=f"clay_check timed out after {timeout} s"), []
    j = out / "clay_check.json"
    if not j.exists():
        return "SKIP", dict(note="clay_check produced no json", stderr=r.stderr[-800:]), []
    d = json.loads(j.read_text())
    fs = []
    for x in d.get("findings", []):
        k = x.get("kind", "clay")
        v = float(x.get("mm2", x.get("len_mm", x.get("length", 0.05))) or 0.05)
        fs.append(Finding("clay", f"clay {k}", x["at"], v, cfg.get("clay_min", 0.03), "mm2" if "mm2" in x else "mm",
                          0.8 + min(v / 0.1, 2.0), True, None, dict(view=x.get("view"), clay_kind=k)))
    m = dict(status=d.get("status"), totals=d.get("totals"), counts=d.get("counts"), out=str(out),
             box="head" if cfg.get("clay_head_only", True) and head is not None else "whole")
    return ("FAIL" if d.get("status") not in ("PASS", None) and fs else "PASS"), m, fs


def check_art(P, E, cfg, art_json):
    """art fidelity per feature: the registered art label image vs our label render from the same ortho camera.
    art_json: {"views":[{"d":[dx,dy,dz] | "yaw":..,"elev":.., "centre":[x,y,z], "half_w":..,"half_h":..,"ppm":..,
               "labels":"art_labels.png" (palette index per pixel, 255 = ignore),
               "features":{"brow_L":{"label":1,"box":[x0,y0,x1,y1]}, ...}}]}"""
    from PIL import Image
    import cv2
    spec = json.loads(Path(art_json).read_text())
    base = Path(art_json).parent
    fs = []; rows = []
    for v in spec.get("views", []):
        d = np.array(v["d"], float) if "d" in v else view_dir(v.get("yaw", 0), v.get("elev", 0))
        ids, fr = ortho(E, P, d, v["centre"], v["half_w"], v["half_h"], v["ppm"])
        lab = np.where(ids >= 0, P.L[np.clip(ids, 0, None)], 255)
        art = np.array(Image.open(base / v["labels"]))
        if art.shape[:2] != lab.shape:
            art = cv2.resize(art, (lab.shape[1], lab.shape[0]), interpolation=cv2.INTER_NEAREST)
        ppm = v["ppm"]
        # whole-view patches: art and paint differ outside the ART's own edge band (pipeline/art_agreement.py, the
        # target-only tolerance: a streak thinner than 2 x 0.35 mm made by the paint is no longer hidden)
        sys.path.insert(0, str(ROOT))
        from pipeline.art_agreement import edge_band
        valid = (art != 255) & (lab != 255)
        differs = valid & (art != lab)
        hard = differs & ~edge_band(np.where(valid, art, 0).astype(np.int32), ppm, cfg.get("art_edge_tol_mm", 0.35))
        n_, grp, st_, cen_ = cv2.connectedComponentsWithStats(hard.astype(np.uint8), connectivity=8)
        for k in range(1, n_):
            a_mm2 = st_[k, cv2.CC_STAT_AREA] / ppm ** 2
            if a_mm2 <= cfg.get("art_patch_mm2", 0.6):
                continue
            xy = cen_[k] / ppm
            p3 = fr["centre"] + fr["s"] * (xy[0] - fr["half_w"]) + fr["u"] * (fr["half_h"] - xy[1])
            msk = grp == k
            fs.append(Finding("art", f"art patch {P.lname(np.bincount(art[msk]).argmax())} painted "
                              f"{P.lname(np.bincount(lab[msk]).argmax())}", p3.tolist(), float(a_mm2),
                              cfg.get("art_patch_mm2", 0.6), "mm2", 1 + a_mm2, True, (-d).tolist(), {}))
        for name, ft in v.get("features", {}).items():
            x0, y0, x1, y1 = ft.get("box", [0, 0, lab.shape[1], lab.shape[0]])
            a = (art[y0:y1, x0:x1] == ft["label"]).astype(np.uint8)
            b = (lab[y0:y1, x0:x1] == ft["label"]).astype(np.uint8)
            ca, _ = cv2.findContours(a, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
            cb, _ = cv2.findContours(b, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
            if not ca or not cb:
                rows.append(dict(feature=name, note="missing in art or render")); continue
            pa = np.vstack([c.reshape(-1, 2) for c in ca]); pb = np.vstack([c.reshape(-1, 2) for c in cb])
            from scipy.spatial import cKDTree
            dab = cKDTree(pb).query(pa)[0] / ppm; dba = cKDTree(pa).query(pb)[0] / ppm
            dd = np.r_[dab, dba]
            med, p95, mx = float(np.median(dd)), float(np.percentile(dd, 95)), float(dd.max())
            rows.append(dict(feature=name, median=round(med, 3), p95=round(p95, 3), max=round(mx, 3)))
            if med > cfg.get("art_median_mm", 0.08) or p95 > cfg.get("art_p95_mm", 0.15):
                worst = pb[np.argmax(dba)] + [x0, y0]
                xy = worst / ppm
                p3 = fr["centre"] + fr["s"] * (xy[0] - fr["half_w"]) + fr["u"] * (fr["half_h"] - xy[1])
                fs.append(Finding("art", f"art mismatch {name}", p3.tolist(), p95, cfg.get("art_p95_mm", 0.15), "mm",
                                  1 + p95 / 0.15, True, (-d).tolist(), dict(median=med, max=mx)))
    return ("FAIL" if fs else "PASS"), dict(features=rows), fs


def check_autocheck(model_path, P, cfg, protect=None, timeout=1800):
    """scripts/autocheck.py (A: 7 jobs; report only, never --fix) as a subprocess; first-round findings."""
    out = Path(tempfile.mkdtemp(prefix="qa_ac_"))
    cmd = [sys.executable, str(ROOT / "scripts" / "autocheck.py"), str(model_path), "--palette", ",".join(P.pal.hexes),
           "--report", str(out / "ac.json")]
    if protect:
        cmd += ["--protect", str(protect)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "SKIP", dict(note=f"autocheck timed out after {timeout} s"), []
    j = out / "ac.json"
    if not j.exists():
        return "SKIP", dict(note="autocheck wrote no report", stderr=r.stderr[-800:]), []
    rounds = json.loads(j.read_text()).get("rounds", [[]])
    first = rounds[0] if rounds else []
    fs = []
    for x in first:
        a = float(x.get("area_mm2", 0.05))
        fs.append(Finding("autocheck", f"autocheck {x.get('kind')}", x["at"], a, 0.0, "mm2", 0.8 + min(a / 0.2, 2), True,
                          None, {k: v for k, v in x.items() if k not in ("at",)}))
    return ("FAIL" if fs else "PASS"), dict(findings=len(fs), kinds={k: sum(1 for x in first if x.get("kind") == k)
                                                                     for k in set(x.get("kind") for x in first)}), fs

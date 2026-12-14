"""qa_az print-level checks: the decoded paint_color 3MF vs the intended labels (Gemini #11), and the sliced G-code
as printed (Gemini #13: diff blobs / thin-feature dropout / rogue tool per Z band / micro-dots).

G-code parsing is the lash-coupon parser (projects/lash_coupon/tools/gcode_predict.py): visible extrusion
(Outer wall, Overhang wall, Top surface, Gap infill, Bridge) sampled every 0.04 mm at the layer's mid height, and the
nearest-path (Voronoi) rule with a 0.2 mm horizontal inset decides which tool prints a surface point.
"""
from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from .core import Finding, components

ROOT = Path(__file__).resolve().parents[2]
VISIBLE = {"Outer wall", "Overhang wall", "Top surface", "Gap infill", "Bridge"}


def decode_3mf(path):
    """our decoder path: (V object-local, F, slot per face (1-based), share, build transform (12,) or None)."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import mesh3mf, paintcodes
    t = mesh3mf.read_3mf(path)
    m = t.mesh
    slot, share = paintcodes.face_slots(m.paint_codes or [""] * len(m.triangles))
    M = None
    if t.build_items:
        tr = t.build_items[0].get("transform")
        if tr:
            M = np.array([float(x) for x in str(tr).split()])
    return m.vertices, m.triangles, slot, share, M


def check_3mf(P, cfg, path):
    V3, F3, slot, share, M = decode_3mf(path)
    cen3 = V3[F3].mean(1)
    same = len(F3) == len(P.F)
    if same:
        d = cen3 - P.cent
        off = np.median(d, 0)
        direct = np.percentile(np.linalg.norm(d - off, axis=1), 99) < 1e-3
    else:
        direct = False
    if direct:
        lab = P.L; s = slot; how = "face order (translation only)"
    else:
        A3 = np.linalg.norm(np.cross(V3[F3[:, 1]] - V3[F3[:, 0]], V3[F3[:, 2]] - V3[F3[:, 0]]), axis=1) / 2
        off = (cen3 * A3[:, None]).sum(0) / A3.sum() - (P.cent * P.area[:, None]).sum(0) / P.area.sum()
        dist, j = P.tree().query(cen3 - off)
        if np.median(dist) > 0.05:
            return "SKIP", dict(note=f"3MF geometry does not match the npz (median {np.median(dist):.3f} mm after "
                                     f"translation; rotated or a different round)"), []
        lab = P.L[j]; s = slot; how = "nearest face after translation"
    nl = int(lab.max()) + 1
    conf = np.zeros((nl, int(s.max()) + 1))
    np.add.at(conf, (lab, s), 1)
    want = conf.argmax(1)
    bad = s != want[lab]
    fs = []
    if bad.any():
        pts = (cen3 - off)[bad]
        t = cKDTree(pts); pr = t.query_pairs(0.5, output_type="ndarray")
        nc, cl = components(len(pts), pr[:, 0] if len(pr) else np.zeros(0, int), pr[:, 1] if len(pr) else np.zeros(0, int))
        for c in range(nc):
            k = cl == c
            fs.append(Finding("decode3mf", "decoded slot differs from label", pts[k].mean(0).tolist(), float(k.sum()), 0,
                              "faces", 2.0 + k.sum() / 50, True, None, {}))
    m = dict(faces_3mf=len(F3), match=how, slot_of_label={P.lname(i): int(want[i]) for i in range(nl) if conf[i].sum()},
             mismatched_faces=int(bad.sum()), split_faces=int((share < 0.999).sum()))
    if cfg.get("printproof"):
        pp = printproof_shares(path)
        if pp is not None:
            # independent decoder (printproof, MIT): its area share per slot vs ours
            A3 = np.linalg.norm(np.cross(V3[F3[:, 1]] - V3[F3[:, 0]], V3[F3[:, 2]] - V3[F3[:, 0]]), axis=1) / 2
            ours = {int(k): float(A3[s == k].sum() / A3.sum()) for k in np.unique(s)}
            m["printproof"] = pp
            m["ours_slot_share"] = {k: round(v, 5) for k, v in ours.items()}
            o_sorted = sorted(ours.values(), reverse=True); p_sorted = sorted(pp["shares"].values(), reverse=True)
            n_ = max(len(o_sorted), len(p_sorted))
            o_sorted += [0.0] * (n_ - len(o_sorted)); p_sorted += [0.0] * (n_ - len(p_sorted))
            dmax = max(abs(a - b) for a, b in zip(o_sorted, p_sorted))
            m["printproof_max_share_diff"] = round(dmax, 5)
            if dmax > cfg.get("printproof_share_tol", 0.002):
                fs.append(Finding("decode3mf", "printproof decodes other colour areas", cen3.mean(0).tolist(), dmax,
                                  cfg.get("printproof_share_tol", 0.002), "share", 5.0, True, None, {}))
    return ("PASS" if not fs else "FAIL"), m, fs


def printproof_shares(path, timeout=300):
    """printproof (C:/Users/tejas/tools/printproof, an independent paint_color decoder) -> GLB -> area share per
    colour. None when it is not installed. ~25 s on a 1.8 M-face part."""
    import shutil, subprocess, tempfile
    cli = Path.home() / "tools" / "printproof" / "dist-lib" / "cli" / "index.js"
    node = shutil.which("node")
    if not cli.exists() or not node:
        return None
    sys.path.insert(0, str(ROOT / "scripts"))
    import glbread
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "pp.glb"
        r = subprocess.run([node, str(cli), str(path), "-o", str(out), "--pivot", "original"], capture_output=True,
                           text=True, timeout=timeout)
        if not out.exists():
            return dict(error=r.stderr[-400:], shares={})
        V, F, C = glbread.load_colored(out)
    A = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    fc = C[F[:, 0]].astype(np.int64)
    key = fc[:, 0] * 65536 + fc[:, 1] * 256 + fc[:, 2]
    u, inv = np.unique(key, return_inverse=True)
    sh = np.bincount(inv, weights=A) / A.sum()
    return dict(faces=int(len(F)), shares={f"#{int(k):06X}": round(float(v), 5) for k, v in zip(u, sh)})


def parse_gcode(path, step=0.04):
    """visible extrusion sample points (x, y, zmid), tool per point, layer index per point (gcode_predict's rules:
    Outer wall, Overhang wall, Top surface, Gap infill, Bridge; points every `step` mm at the layer's mid height)."""
    seg = []
    tool, vis, zc, lh, x, y, li = 0, False, 0.0, 0.16, None, None, 0
    with open(path, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            c0 = ln[:1]
            if c0 == ";":
                if ln.startswith(";TYPE:"):
                    vis = ln[6:].strip() in VISIBLE
                elif ln.startswith(";Z:"):
                    zc = float(ln[3:]); li += 1
                elif ln.startswith(";HEIGHT:"):
                    lh = float(ln[8:])
                continue
            if c0 == "T" and ln[1:2].isdigit():
                tool = int(ln[1:].split()[0]); continue
            if c0 == "G" and ln[1:3] in ("1 ", "0 ", "2 ", "3 "):
                nx, ny, e = x, y, 0.0
                for tok in ln.split(";")[0].split()[1:]:
                    k = tok[:1]
                    if k == "X":
                        nx = float(tok[1:])
                    elif k == "Y":
                        ny = float(tok[1:])
                    elif k == "E":
                        e = float(tok[1:])
                if vis and e > 0 and x is not None and (nx != x or ny != y):
                    seg.append((x, y, nx, ny, zc - lh / 2, tool, li))
                x, y = nx, ny
    if not seg:
        return np.zeros((0, 3)), np.zeros(0, np.int8), np.zeros(0, np.int32)
    S = np.array(seg)
    L = np.hypot(S[:, 2] - S[:, 0], S[:, 3] - S[:, 1])
    k = np.maximum(2, (L / step).astype(np.int64) + 1)
    rep = np.repeat(np.arange(len(S)), k)
    t = (np.arange(len(rep)) - np.repeat(np.cumsum(k) - k, k)) / np.repeat(k - 1, k)
    Sx = S[rep]
    P = np.stack([Sx[:, 0] + (Sx[:, 2] - Sx[:, 0]) * t, Sx[:, 1] + (Sx[:, 3] - Sx[:, 1]) * t, Sx[:, 4]], 1)
    return P, Sx[:, 5].astype(np.int8), Sx[:, 6].astype(np.int32)


def _model_to_print(P, sliced_3mf, placement):
    """affine npz -> print frame: fit npz vertices to the sliced 3MF's object vertices (same order), then its build
    transform; falls back to placement offset + build transform (gcode_predict)."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import mesh3mf
    t3 = mesh3mf.read_3mf(sliced_3mf)
    Vo = t3.mesh.vertices
    tr = t3.build_items[0].get("transform") if t3.build_items else None
    Mx = np.array([float(x) for x in str(tr).split()]) if tr else np.r_[np.eye(3).ravel(), 0, 0, 0]
    R, t = Mx[:9].reshape(3, 3), Mx[9:]
    if len(Vo) == len(P.V):
        A = np.c_[P.V, np.ones(len(P.V))]
        sel = np.arange(0, len(P.V), max(1, len(P.V) // 200000))
        X, *_ = np.linalg.lstsq(A[sel], Vo[sel], rcond=None)
        err = np.linalg.norm(A[sel] @ X - Vo[sel], axis=1)
        if np.percentile(err, 99) < 0.01:
            M3, b3 = X[:3], X[3]
            return M3 @ R, b3 @ R + t, "fitted to the sliced 3MF vertices"
    off = np.array(json.loads(Path(placement).read_text()).get("offset", [0, 0, 0]), float)
    return R, off @ R + t, "placement offset + build transform"


def _register_xy(tree, Gp, Q, lg, n=20000):
    """Orca may turn the object about Z and move it on the plate: 2D rigid ICP (rotation about Z + XY shift), started
    from 0/90/180/270 deg with the XY centres matched; returns (3x3 Rz applied about Q's mean, shift)."""
    rng = np.random.default_rng(2)
    S = Q[rng.choice(len(Q), min(n, len(Q)), replace=False)]
    c = Q.mean(0)
    gc = np.r_[(Gp[:, :2].min(0) + Gp[:, :2].max(0)) / 2, 0]
    best = None
    starts = []
    # closed-form start: the per-Z-band centroid track (a tilted figure leans: a long line) aligned by 2D Procrustes
    zb = np.floor(Q[:, 2] / 2).astype(int); zg = np.floor(Gp[:, 2] / 2).astype(int)
    A_, B_ = [], []
    for b in np.intersect1d(np.unique(zb), np.unique(zg)):
        kq, kg = zb == b, zg == b
        if kq.sum() >= 200 and kg.sum() >= 200:
            A_.append(Q[kq, :2].mean(0)); B_.append(Gp[kg, :2].mean(0))
    if len(A_) >= 4:
        A_, B_ = np.array(A_), np.array(B_)
        ma, mb = A_.mean(0), B_.mean(0)
        U, _, Vt = np.linalg.svd((A_ - ma).T @ (B_ - mb))
        R2 = U @ Vt
        if np.linalg.det(R2) < 0:
            U[:, -1] *= -1; R2 = U @ Vt
        Rz = np.eye(3); Rz[:2, :2] = R2
        starts.append(("track", Rz, np.r_[mb, 0] - c - (np.r_[ma, 0] - c) @ Rz))
    for a0 in (0, 90, 180, 270):
        th = np.radians(a0)
        Rz = np.array([[np.cos(th), np.sin(th), 0], [-np.sin(th), np.cos(th), 0], [0, 0, 1]])
        A = (S - c) @ Rz + c
        qc = np.r_[(A[:, :2].min(0) + A[:, :2].max(0)) / 2, 0]
        starts.append((a0, Rz, gc - qc))
    for a0, Rz, sh in starts:
        sh = np.asarray(sh, float).copy(); sh[2] = 0
        for ub in (8, 4, 2, 1, 0.5, 0.5, 0.5):
            B = (S - c) @ Rz + c + sh
            d, j = tree.query(B, distance_upper_bound=ub, workers=-1)
            ok = np.isfinite(d)
            if ok.sum() < 100:
                break
            src, dst = B[ok, :2], Gp[j[ok], :2]
            ms, md = src.mean(0), dst.mean(0)
            U, _, Vt = np.linalg.svd((src - ms).T @ (dst - md))
            R2 = U @ Vt
            if np.linalg.det(R2) < 0:
                U[:, -1] *= -1; R2 = U @ Vt
            # p' = (p - ms) @ R2 + md  -> fold into Rz (about c) and sh
            R3 = np.eye(3); R3[:2, :2] = R2
            cc = np.r_[ms, 0]
            Rz = Rz @ R3
            sh = (c + sh - cc) @ R3 + np.r_[md, 0] - c
        B = (S - c) @ Rz + c + sh
        d, _ = tree.query(B, distance_upper_bound=5.0, workers=-1)
        med = float(np.median(d))
        lg(f"register start {a0}: median {med:.3f} mm")
        if best is None or med < best[0]:
            best = (med, Rz, sh)
    return best[1], best[2]


def check_gcode(P, cfg, gcode, sliced_3mf, placement):
    pl = json.loads(Path(placement).read_text())
    Rm, tm, how = _model_to_print(P, sliced_3mf, placement)
    to_slot = pl.get("to_slot") or cfg.get("tool_map")
    import time as _t
    T0 = _t.time()
    lg = lambda msg: print(f"      gcode {_t.time() - T0:6.1f} s {msg}", flush=True)
    Gp, Gt, Gl = parse_gcode(gcode)
    lg(f"parsed {len(Gp):,} visible points")
    if not len(Gp):
        return "SKIP", dict(note="no visible extrusion found in the G-code"), []
    tree = cKDTree(Gp)
    rng = np.random.default_rng(1)
    n = cfg.get("gcode_samples", 300000)
    f = rng.choice(len(P.F), n, p=P.area / P.area.sum())
    u = rng.random((n, 2)); fl = u.sum(1) > 1; u[fl] = 1 - u[fl]
    T = P.V[P.F[f]]
    X = T[:, 0] + u[:, :1] * (T[:, 1] - T[:, 0]) + u[:, 1:] * (T[:, 2] - T[:, 0])
    Xp = X @ Rm + tm
    Np = P.normal[f] @ Rm; Np /= np.maximum(np.linalg.norm(Np, axis=1, keepdims=True), 1e-12)
    Q = Xp - 0.2 * Np * np.array([1.0, 1.0, 0.0])
    Rz, shift = _register_xy(tree, Gp, Q, lg)
    c0 = Q.mean(0)
    Q = (Q - c0) @ Rz + c0 + shift
    Xp = (Xp - c0) @ Rz + c0 + shift
    Rm, tm = Rm @ Rz, (tm - c0) @ Rz + c0 + shift          # full npz -> print map, for the way back
    dist, j = tree.query(Q, distance_upper_bound=5.0, workers=-1)
    j = np.minimum(j, len(Gp) - 1)
    lg(f"registered: median path distance {np.median(dist):.3f} mm")
    tl = Gt[j].astype(np.int64)
    lab = P.L[f]
    if to_slot is None:
        conf = np.zeros((int(lab.max()) + 1, int(tl.max()) + 1)); np.add.at(conf, (lab, tl), 1)
        to_slot = conf.argmax(1).tolist()
    want = np.array(to_slot)[np.clip(lab, 0, len(to_slot) - 1)]
    near = dist < cfg.get("gcode_near_mm", 0.35)
    med = float(np.median(dist))
    if med > 0.5:
        return "SKIP", dict(note=f"G-code does not line up with the model (median path distance {med:.2f} mm)"), []
    d_b = getattr(P, "_bdist", None)
    deep = d_b[f] >= cfg.get("gcode_deep_mm", 0.2) if d_b is not None else np.ones(n, bool)
    bad = near & deep & (tl != want)
    per = P.area.sum() / n
    fs = []
    judged = int((near & deep).sum())
    lg(f"judged {judged:,} deep samples, {int(bad.sum()):,} printed with another tool")
    if judged and bad.sum() > 0.2 * judged:
        conf = np.zeros((int(lab.max()) + 1, int(tl.max()) + 1)); np.add.at(conf, (lab[near & deep], tl[near & deep]), 1)
        return "FAIL", dict(note="tool map broken: over 20 % of the deep surface prints with another tool than planned",
                            bad_share=round(float(bad.sum() / judged), 3), planned=list(map(int, to_slot)),
                            printed_majority=conf.argmax(1).tolist(), transform=how), \
            [Finding("gcode", "tool map broken", X[bad].mean(0).tolist(), float(bad.sum() / judged), 0.2, "share", 9.0,
                     True, None, {})]
    if bad.any():
        pts = X[bad]
        tr = cKDTree(pts); pr = tr.query_pairs(0.3, output_type="ndarray")
        nc, cl = components(len(pts), pr[:, 0] if len(pr) else np.zeros(0, int), pr[:, 1] if len(pr) else np.zeros(0, int))
        cnt = np.bincount(cl)
        for c in np.flatnonzero(cnt * per >= cfg.get("gcode_blob_warn_mm2", 0.1)):
            k = cl == c
            a = float(cnt[c] * per)
            fs.append(Finding("gcode", f"printed T{np.bincount(tl[bad][k]).argmax()} where "
                              f"{P.lname(np.bincount(lab[bad][k]).argmax())} is designed", pts[k].mean(0).tolist(), a,
                              cfg.get("gcode_blob_mm2", 0.5), "mm2", 1 + a, a >= cfg.get("gcode_blob_mm2", 0.5), None,
                              dict(mm2=round(a, 3))))
    lg("samples judged")
    # thin features: share of their samples printed with the right tool
    drop = 0
    if hasattr(P, "_comp") and d_b is not None:
        nc_, comp, carea, clab = P._comp
        fc = comp[f]
        thin_c = np.flatnonzero(carea >= 0.1)
        maxd = np.zeros(nc_); np.maximum.at(maxd, comp, np.where(np.isfinite(d_b), d_b, 9))
        cand = np.zeros(nc_, bool); cand[thin_c] = True; cand &= maxd < 0.3
        sel = cand[fc] & near
        if sel.any():
            ok = np.bincount(fc[sel], (tl[sel] == want[sel]).astype(float), nc_)
            tot = np.bincount(fc[sel], minlength=nc_)
            for c in np.flatnonzero((tot >= 10) & (ok / np.maximum(tot, 1) < 0.5)):
                k = sel & (fc == c)
                fs.append(Finding("gcode", f"thin {P.lname(clab[c])} drops out in the print", X[k].mean(0).tolist(),
                                  float(ok[c] / tot[c]), 0.5, "printed share", 2.5, True, None,
                                  dict(mm2=round(float(carea[c]), 3))))
                drop += 1
    lg("thin dropouts")
    # rogue tool per Z band
    zb = 0.5
    zr = np.floor(Gp[:, 2] / zb).astype(np.int64)
    zs = np.floor(Xp[:, 2] / zb).astype(np.int64)
    rogue = 0
    exp = {}
    for b_, w_ in zip(zs, want):
        exp.setdefault(int(b_), set()).add(int(w_))
    Rinv = np.linalg.inv(Rm)
    ob = np.argsort(zr, kind="stable"); zs_ = zr[ob]
    bst = np.flatnonzero(np.r_[True, zs_[1:] != zs_[:-1]]); ben = np.r_[bst[1:], len(zs_)]
    for s0, e0 in zip(bst, ben):
        b_ = int(zs_[s0]); ii = ob[s0:e0]
        tools_here = np.bincount(Gt[ii].astype(np.int64))
        e = exp.get(b_, set()) | exp.get(b_ - 1, set()) | exp.get(b_ + 1, set())
        for tt in np.flatnonzero(tools_here >= 50):
            if tt not in e and e:
                p = Gp[ii][Gt[ii] == tt].mean(0)
                pm = (p - tm) @ Rinv
                fs.append(Finding("gcode", f"rogue tool T{tt} at Z {b_ * zb:.1f}", pm.tolist(), float(tools_here[tt]), 0,
                                  "points", 2.0, True, None, {}))
                rogue += 1
    lg("rogue tools")
    # micro-dots: a tool's visible path pieces shorter than 1.2 mm in one layer, alone on the layers next to it
    dots = 0
    key = Gl.astype(np.int64) * 16 + Gt
    order = np.argsort(key, kind="stable")
    ks = key[order]
    st = np.flatnonzero(np.r_[True, ks[1:] != ks[:-1]]); en = np.r_[st[1:], len(ks)]
    rng_of = {int(ks[s0]): (s0, e0) for s0, e0 in zip(st, en)}
    for s0, e0 in zip(st, en):
        li, tt = int(ks[s0] // 16), int(ks[s0] % 16)
        idx = order[s0:e0]
        P2 = Gp[idx, :2]
        if len(P2) < 2:
            continue
        brk = np.flatnonzero(np.linalg.norm(np.diff(P2, axis=0), axis=1) > 0.3) + 1
        rs = np.r_[0, brk]; re_ = np.r_[brk, len(P2)]
        short = [(a_, b_) for a_, b_ in zip(rs, re_) if np.ptp(P2[a_:b_, 0]) < 1.2 and np.ptp(P2[a_:b_, 1]) < 1.2]
        if not short:
            continue
        tr2 = cKDTree(P2)
        for a_, b_ in short:
            c2 = P2[a_:b_].mean(0)
            hits = np.asarray(tr2.query_ball_point(c2, 0.5 + 0.6), np.int64)
            if np.any((hits < a_) | (hits >= b_)):
                continue
            iso = True
            for dl in (-1, 1):
                r_ = rng_of.get((li + dl) * 16 + tt)
                if r_ is not None and np.min(np.linalg.norm(Gp[order[r_[0]:r_[1]], :2] - c2, axis=1)) < 0.5:
                    iso = False; break
            if not iso:
                continue
            dots += 1
            if dots <= 50:
                p = np.r_[c2, Gp[idx[a_], 2]]
                pm = (p - tm) @ Rinv
                fs.append(Finding("gcode", f"micro-dot T{tt}", pm.tolist(), float(max(np.ptp(P2[a_:b_], 0))), 1.2,
                                  "mm", 0.9, False, None, dict(layer=li)))
    lg(f"micro-dots {dots}")
    m = dict(transform=how, xy_shift=np.round(shift, 3).tolist(),
             z_turn_deg=round(float(np.degrees(np.arctan2(Rz[0, 1], Rz[0, 0]))), 2), points=len(Gp), samples=n, judged=int((near & deep).sum()), median_path_mm=round(med, 3),
             mismatch_mm2=round(float(bad.sum() * per), 3), dropouts=drop, rogue=rogue, micro_dots=dots,
             to_slot=list(map(int, to_slot)))
    fail = any(f_.fail for f_ in fs)
    return ("FAIL" if fail else ("WARN" if fs else "PASS")), m, fs

#!/usr/bin/env python3
"""Make the thin features that fail scripts/fragile_gate.py strong, then run the gate again.

    python scripts/fragile_fix.py part.npz -o out_dir --frame-labels 1 [--src-3mf Part-U1.3mf] [--slice]
                                  [--gmax-up 4] [--gmax-low 4] [--gmax-arm 5] [--no-lintel] [--no-blockers]
                                  [--front-hidden]

Why this exists (owner, 2026-12-02: "the gate should find and make it strong"): family #00025 v11's glasses snapped
at support removal (a 26 h print), and the repair that worked on the family 70th parts was job code
(projects/family_70th_birthday/color/glasses_fuse/fuse70.py plus two scratch prototypes).  This is that plan as one
shared tool.  It never writes in place: out_dir gets <stem>_fixed.npz, and <stem>_fixed.3mf when --src-3mf is given.

What it does to a failing GLASSES FRAME (a failing feature whose colour is in --frame-labels; give it the part as it
was BEFORE any earlier fuse):
  1. JOIN (from fuse70.py).  Seen along the pair's own forward axis: rims widened to >= 1.25 mm face-on and 1.6 mm
     deep; behind the rim, frame-colour material from the rim back into the face wherever the face is within
     --gmax (1.8 mm), within --gmax-up behind the upper rims (brow) and --gmax-low behind the lower rims (cheek).
     Never at the outer quarter of each side (joins there show as "wings" in 3/4 views), 0.5 mm back from the lens
     opening, onto skin (or the frame's own colour) only.  Arms thickened to >= 1.5 mm and joined to the head where
     it is within --gmax-arm; nothing an arm join adds may show through a lens.
  2. LINTEL (from the grandpa study, lintel70.py).  Under each upper rim the air between the horizontal plane
     through the rim's bottom edge and the rim / join above is filled back to the face, so the lens top is one flat
     underside that prints as a BRIDGE (11 mm, anchored both ends) instead of a 15 deg shelf that needs support
     inside the ring.  Nothing goes below the rim's bottom edge: a level front view is unchanged.
     With --gmax-up 0 there is no sloped join up to the brow; the lintel is then a slab of the rim's own height
     whose top falls away behind the rim (--top-slope, 20 deg) down to --min-thick, so it is hidden from above.
  3. SUPPORT BLOCKERS (from blockers3mf.py).  The frame-colour faces under each lens top get Orca's
     paint_supports="8" in the 3MF, so no support branch is grown inside the ring.  Blockers WITHOUT the lintel
     printed 73 mm of wall in mid-air on grandpa: the two go together.
--front-hidden (2026-12-03, the "brow gap" variant): joins and lintel are kept only where the straight, level front
view cannot see them as new (inside the frame's own silhouette, or behind what is seen there).  The skin between
brow and upper rim stays; the rim's own widening stays.  Costs joined length: see docs/FRAGILE_PARTS.md.
Then the gate runs on the result (with --slice: on the real G-code) and both sets of numbers are printed.

What it does NOT do: invent geometry for anything that is not a frame.  A failing finger, staff, strand or hair
lock is listed with its numbers and the options (thicken it in the art and regenerate; join it to the body it
passes; split it off and print it lying down; block supports and re-orient).  That is a design decision.

After this: the job's own topology repair, export, print_gate.py --slice and verify_3mf.py still apply.
Needs embreex + manifold3d + scikit-image (the e3d venv).  No trimesh.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fragile_gate as FG  # noqa: E402

PX, VX, OVER, SINK = 0.05, 0.06, 0.25, 0.35
WMIN, DMIN, INSET, ARM_MIN = 1.25, 1.6, 0.5, 1.5

OPTIONS_NOT_FRAME = [
    "thicken it in the approved art and regenerate the model (free span <= 13 mm, section >= 1.9 mm2)",
    "join it to the body it passes (a hand to the chest, a strand to the shirt): a design change, show the owner",
    "split it off as its own part, print it lying down, glue it (scripts/fig.py parts)",
    "keep it, but block supports on it and choose a print orientation where it needs none",
]


def scene_of(V, F):
    import embreex.rtcore_scene as rtcs
    from embreex.mesh_construction import TriangleMesh
    s = rtcs.EmbreeScene()
    TriangleMesh(s, np.asarray(V, np.float32)[np.asarray(F)])
    return s


def _union(V, F, L, extra, Wv, ff, FL, log):
    """Union a fill mesh into the part (manifold3d, explicit face_id: as_original() scrambles colours)."""
    import manifold3d as mf
    model = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32),
                                face_id=np.arange(len(F), dtype=np.uint32)))
    if model.status() != mf.Error.NoError:
        raise SystemExit(f"part is not a valid manifold: {model.status()}")
    e1 = Wv[ff[:, 1]] - Wv[ff[:, 0]]
    e2 = Wv[ff[:, 2]] - Wv[ff[:, 0]]
    if np.einsum("ij,ij->i", Wv[ff[:, 0]] - Wv.mean(0), np.cross(e1, e2)).sum() < 0:
        ff = ff[:, ::-1]
    fm = mf.Manifold(mf.Mesh(vert_properties=Wv.astype(np.float32), tri_verts=ff.astype(np.uint32)))
    if fm.status() != mf.Error.NoError:
        raise SystemExit(f"fill is not a valid manifold: {fm.status()}")
    pieces = [p for p in fm.decompose() if p.volume() > 0.02]
    out, ids = model, []
    for p in pieces:
        p = p.as_original()
        ids.append(p.original_id())
        out = out + p
    parts = out.decompose()
    if len(parts) > 1:
        out = max(parts, key=lambda p: p.volume())
    mg = out.to_mesh()
    V2 = np.asarray(mg.vert_properties)[:, :3].astype(np.float64)
    F2 = np.asarray(mg.tri_verts).astype(np.int64)
    run_idx, run_oid, fid = np.asarray(mg.run_index), np.asarray(mg.run_original_id), np.asarray(mg.face_id)
    tri_run = np.searchsorted(run_idx[1:], np.arange(len(F2)) * 3, side="right")
    from_model = ~np.isin(run_oid[tri_run], ids)
    L2 = np.full(len(F2), FL, dtype=L.dtype)
    L2[from_model] = L[fid[from_model]]
    ex2 = {}
    for k, v in extra.items():
        a = np.zeros(len(F2), dtype=v.dtype) if v.dtype == bool else np.full(len(F2), -1, dtype=v.dtype)
        a[from_model] = v[fid[from_model]]
        ex2[k] = a
    log(f"    union: {len(F):,} -> {len(F2):,} faces, volume {model.volume():.1f} -> {out.volume():.1f} mm3, "
        f"bodies {len(out.decompose())}")
    return V2, F2, L2, ex2


def _mesh_fill(fill, origin, axes, sigma=0.7):
    """Marching cubes of a voxel fill -> world vertices (Taubin smoothed) and faces."""
    from skimage import measure
    from scipy import sparse
    fld = ndimage.gaussian_filter(np.pad(fill, 2).astype(np.float32), sigma)
    vv, ff, _, _ = measure.marching_cubes(fld, 0.5, spacing=(VX, VX, VX))
    vv = vv - 2 * VX
    Wv = origin[None] + vv[:, :1] * axes[0] + vv[:, 1:2] * axes[1] + vv[:, 2:3] * axes[2]
    n = len(Wv)
    i = np.r_[ff[:, 0], ff[:, 1], ff[:, 2], ff[:, 1], ff[:, 2], ff[:, 0]]
    j = np.r_[ff[:, 1], ff[:, 2], ff[:, 0], ff[:, 0], ff[:, 1], ff[:, 2]]
    A = sparse.csr_matrix((np.ones(len(i)), (i, j)), shape=(n, n))
    A.data[:] = 1.0
    deg = np.asarray(A.sum(1)).ravel()
    for _ in range(6):
        for lam in (0.5, -0.53):
            Wv = Wv + lam * (A @ Wv / deg[:, None] - Wv)
    return Wv, ff


# ------------------------------------------------------------------ 0. --front-hidden
def _vis_of(V, F, L, FL, seed, front):
    """What the level front view shows before the fix: the scene, and the faces of the frame's own colour patch."""
    from scipy import sparse
    from scipy.sparse.csgraph import connected_components
    idx = np.flatnonzero(L == FL)
    f = F[idx]
    e = np.sort(np.r_[f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], axis=1)
    key = e[:, 0] * (len(V) + 1) + e[:, 1]
    own = np.tile(np.arange(len(idx)), 3)
    o_ = np.argsort(key, kind="stable")
    same = key[o_][1:] == key[o_][:-1]
    a, b = own[o_][:-1][same], own[o_][1:][same]
    g = sparse.coo_matrix((np.ones(len(a)), (a, b)), shape=(len(idx), len(idx)))
    _, comp = connected_components(g, directed=False)
    pos = np.full(len(F), -1, np.int64); pos[idx] = np.arange(len(idx))
    sd = pos[seed]; sd = sd[sd >= 0]
    frame = np.zeros(len(F), bool)
    frame[idx[np.isin(comp, np.unique(comp[sd]))]] = True
    v = -np.asarray(front, float); v[2] = 0.0; v /= np.linalg.norm(v)
    return dict(scene=scene_of(V, F), frame=frame, v=v, front=np.asarray(front, float), seed_c=V[F[seed]].mean(1))


def _front_clip(fill, origin, axes, vis, log, what):
    """Keep only the fill that the straight, level front view cannot see as something new: voxels whose line of
    sight first meets the frame itself (they sit inside the frame's own front silhouette) or that lie behind
    whatever is seen there (skin, eye, brow).  The rim's own widening (to 1.25 mm face-on) is not passed through
    here: that is the approved slim rim, not a join."""
    ii = np.argwhere(fill)
    if not len(ii):
        return fill
    P = origin[None] + (ii[:, :1] * axes[0] + ii[:, 1:2] * axes[1] + ii[:, 2:3] * axes[2]) * VX
    v = vis["v"]
    res = vis["scene"].run((P - v * 200.0).astype(np.float32), np.repeat(v[None].astype(np.float32), len(P), 0), output=1)
    hit = res["geomID"] >= 0
    onframe = hit & vis["frame"][np.maximum(res["primID"], 0)]
    hidden = hit & (res["tfar"] < 200.0 - 0.3)
    bad = np.zeros_like(fill)
    bad[tuple(ii[~(onframe | hidden)].T)] = True
    cross = np.abs(np.array([a @ v for a in axes])) < 0.8          # grow the cut sideways only, not along the view
    st = np.zeros((3, 3, 3), bool); st[1, 1, 1] = True
    for k in np.flatnonzero(cross):
        sl = [1, 1, 1]; sl[k] = slice(None); st[tuple(sl)] = True
    out = fill & ~ndimage.binary_dilation(bad, st)
    log(f"    front-hidden: {what} {fill.sum() * VX ** 3:.1f} -> {out.sum() * VX ** 3:.1f} mm3 "
        f"({bad.sum() * VX ** 3:.1f} mm3 would have shown from the level front)")
    return out


# ------------------------------------------------------------------ 1. joins (fuse70.py, generalised)
def fuse_pair(V, F, L, extra, FL, box, front, o, log):
    """Join one pair of glasses to the face.  Returns (V, F, L, extra, frame) or None when no rim is found."""
    sc = scene_of(V, F)
    c = V[F].mean(1)
    nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    ar = np.linalg.norm(nrm, axis=1) / 2
    nrm /= 2 * ar[:, None] + 1e-12

    def cast(org, d):
        res = sc.run(org.astype(np.float32), np.repeat(np.asarray(d, np.float32)[None], len(org), 0), output=1)
        return res["geomID"] >= 0, res["tfar"].astype(float), res["primID"].astype(np.int64)

    def three(org, d):
        h1, t1, p1 = cast(org, d)
        h2, t2, _ = cast(org + d * (t1 + 1e-3)[:, None], d)
        h3, t3, p3 = cast(org + d * (t1 + t2 + 2e-3)[:, None], d)
        return h1, t1, p1, np.where(h1 & h2, t2, np.inf), np.where(h1 & h2 & h3, t3, np.inf), p3

    b = np.asarray(box, float).reshape(3, 2)
    inbox = ((c >= b[:, 0]) & (c <= b[:, 1])).all(1)
    fwd = np.asarray(front, float) / np.linalg.norm(front)
    cand = inbox & (L == FL) & (nrm @ fwd > 0.7)
    if cand.sum() < 50:
        return None
    for _ in range(4):
        sel = cand & (nrm @ fwd > 0.9)
        if not sel.any():
            break
        fwd = (nrm[sel] * ar[sel, None]).sum(0)
        fwd /= np.linalg.norm(fwd)
    d = -fwd
    up = np.array([0, 0, 1.0]) - d[2] * d
    up /= np.linalg.norm(up)
    r = np.cross(d, up)
    P = c[cand]
    cen = (P * ar[cand, None]).sum(0) / ar[cand].sum()
    HW = max(30.0, float(np.abs((P - cen) @ r).max()) + 6.0)
    HHH = max(16.0, float(np.abs((P - cen) @ up).max()) + 6.0)
    W, Hh = int(2 * HW / PX), int(2 * HHH / PX)
    gx, gy = np.meshgrid((np.arange(W) + 0.5) * PX - HW, HHH - (np.arange(Hh) + 0.5) * PX)
    org = cen[None] + gx.reshape(-1, 1) * r + gy.reshape(-1, 1) * up - d * 60
    h1, t1, p1, ex, gp, p3 = three(org, d)
    blk = h1 & (L[np.maximum(p1, 0)] == FL)
    M = (blk & (ex < 3.0) & (gp > 0.15)).reshape(Hh, W)
    # lashes that touch the rim: thin bits reaching more than 0.7 mm into the lens opening
    k_ = int(np.ceil(0.3 / PX))
    a_, b_ = np.mgrid[-k_:k_ + 1, -k_:k_ + 1]
    thin = M & ~ndimage.binary_opening(M, (a_ ** 2 + b_ ** 2) <= k_ * k_)
    dext = ndimage.distance_transform_edt(ndimage.binary_fill_holes(M)) * PX
    lash = ndimage.binary_dilation(thin & (dext > 0.7), iterations=1) & thin
    M &= ~lash
    lab, nl = ndimage.label(M)
    sz = ndimage.sum(M, lab, range(1, nl + 1))
    M = np.isin(lab, 1 + np.flatnonzero(sz * PX * PX > 2.0))
    big = np.isin(lab, 1 + np.flatnonzero(sz * PX * PX > 8.0))
    holes = ndimage.binary_fill_holes(big) & ~big
    for k in np.unique(lab[M]):
        comp = lab == k
        if (comp & holes).sum() > 0.5 * comp.sum():
            M &= ~comp
    if M.sum() * PX * PX < 8.0:
        return None
    fmed = float(np.median(t1.reshape(Hh, W)[M]))
    T1 = t1.reshape(Hh, W) - fmed
    tf = T1
    tb = (t1 + ex).reshape(Hh, W) - fmed
    ts = (t1 + ex + gp).reshape(Hh, W) - fmed
    lab_behind = np.where(np.isfinite(gp), L[np.maximum(p3, 0)], -1).reshape(Hh, W)
    lab_first = np.where(h1, L[np.maximum(p1, 0)], -1).reshape(Hh, W)
    M &= np.isfinite(tf) & (tf < 2.5)
    valid = M & np.isfinite(tf) & np.isfinite(tb)
    idx = tuple(ndimage.distance_transform_edt(~valid, return_distances=False, return_indices=True))
    tf_e = tf[idx]
    tb_e = np.maximum(tb[idx], tf_e + DMIN)
    ys, xs = np.nonzero(M)
    X, Y = gx[ys, xs], gy[ys, xs]
    from skimage.morphology import skeletonize
    sk0 = skeletonize(M)
    wmed = 2 * np.median(ndimage.distance_transform_edt(M)[sk0]) * PX
    w_add = max(0.0, (WMIN - wmed) / 2)
    kk = int(np.ceil(w_add / PX))
    yy, xx = np.mgrid[-kk:kk + 1, -kk:kk + 1]
    Mw = (ndimage.binary_dilation(M, (xx ** 2 + yy ** 2) * PX * PX <= w_add ** 2 + 1e-9) | M) if w_add > 0 else M.copy()
    lens = ndimage.binary_fill_holes(Mw) & ~Mw
    beh_lab = np.where(M, lab_behind, lab_first)
    beh_t = np.where(M, ts, T1)
    with np.errstate(invalid="ignore"):
        gap = beh_t - tb_e
    inset = ndimage.distance_transform_edt(~lens) * PX >= INSET
    xc, hw = 0.5 * (gx[M].min() + gx[M].max()), 0.5 * (gx[M].max() - gx[M].min())
    outer = np.abs(gx - xc) > (1.0 - o.outer_free) * hw
    okb = Mw & np.isfinite(gap) & (gap > 0.05) & inset & ~outer
    fillF = okb & (gap <= o.gmax) & np.isin(beh_lab, o.onto + [FL])
    has = lens.any(0)
    rows = np.arange(Hh)[:, None]
    if o.gmax_low > 0 and has.any():
        bot = np.where(has, Hh - 1 - np.argmax(lens[::-1], axis=0), -1)
        lr = (has[None] & (rows > bot[None])) | (~has[None] & (rows > int(np.median(bot[has]))))
        fillF |= okb & lr & (gap <= o.gmax_low) & np.isin(beh_lab, o.onto)
    if o.gmax_up > 0 and has.any():
        top = np.where(has, np.argmax(lens, axis=0), Hh)
        ur = has[None] & (rows < top[None])
        fillF |= okb & ur & (gap <= o.gmax_up) & np.isin(beh_lab, o.onto + [FL])
    log(f"    rims face-on {M.sum() * PX * PX:.1f} mm2, {np.ptp(X):.1f} x {np.ptp(Y):.1f} mm; width {wmed:.2f} -> "
        f"{max(wmed, WMIN):.2f} mm; depth median {np.median((tb - tf)[M]):.2f} -> {np.median((tb_e - tf_e)[Mw]):.2f} mm; "
        f"joined face-on over {fillF.sum() * PX * PX:.1f} mm2")
    p0 = cen - d * 60 + d * fmed
    # ---- arms, seen from each side
    arms = {}
    for side, sgn in (("L", -1), ("R", +1)):
        x_edge = X.max() if sgn > 0 else X.min()
        look = -sgn * r
        T = np.arange(-1, 34, PX) + PX / 2
        Yv = np.arange(Y.max() + 4, Y.min() - 4, -PX) - PX / 2
        gt_, gy_ = np.meshgrid(T, Yv)
        start = abs(x_edge) + 6.0
        org = p0[None] + gt_.reshape(-1, 1) * d + gy_.reshape(-1, 1) * up + r * (sgn * start)
        a1, at1, ap1, aex, agp, _ = three(org, look)
        ablk = a1 & (L[np.maximum(ap1, 0)] == FL)
        S = (ablk & (aex < 3.0) & (agp > 0.15)).reshape(gt_.shape)
        xo = (start - at1).reshape(gt_.shape)
        S &= (np.abs(xo - abs(x_edge)) < 5.0) & (gt_ > 1.0)
        lab, nl = ndimage.label(S)
        if nl == 0:
            continue
        sz = ndimage.sum(S, lab, range(1, nl + 1)) * PX * PX
        S = np.isin(lab, 1 + np.flatnonzero(sz > 2.0))
        if not S.any():
            continue
        agap = agp.reshape(gt_.shape)
        fillA = S & np.isfinite(agap) & (agap <= o.gmax_arm)
        arms[side] = dict(T=T, Y=Yv, S=S, fill=fillA, xo=xo, ex=aex.reshape(gt_.shape), gp=agap, sgn=sgn)
        log(f"    arm {side}: thickness median {np.median(aex.reshape(gt_.shape)[S]):.2f} mm, joined to the head over "
            f"{fillA.sum() / max(1, S.sum()) * 100:.0f} % of its side area")
    # ---- voxel fill in the pair's frame (x along r, y along up, t along d from p0)
    ys_, xs_ = np.nonzero(Mw)
    ext = [gx[ys_, xs_].min() - 1, gx[ys_, xs_].max() + 1, gy[ys_, xs_].min() - 1, gy[ys_, xs_].max() + 1]
    tmax = max(float(np.nanmax(np.where(fillF, beh_t, -np.inf))) if fillF.any() else -np.inf,
               float(np.nanmax(np.where(Mw, tb_e, -np.inf)))) + 1.0
    for s in arms.values():
        if s["fill"].any():
            if s["sgn"] < 0:
                ext[0] = min(ext[0], -s["xo"][s["fill"]].max() - 1)
            else:
                ext[1] = max(ext[1], s["xo"][s["fill"]].max() + 1)
            ext[2] = min(ext[2], s["Y"][s["fill"].any(1)].min() - 1)
            ext[3] = max(ext[3], s["Y"][s["fill"].any(1)].max() + 1)
            tmax = max(tmax, s["T"][s["fill"].any(0)].max() + 1)
        if s["S"].any():
            if s["sgn"] < 0:
                ext[0] = min(ext[0], -s["xo"][s["S"]].max() - 1)
            else:
                ext[1] = max(ext[1], s["xo"][s["S"]].max() + 1)
            ext[2] = min(ext[2], s["Y"][s["S"].any(1)].min() - 1)
            ext[3] = max(ext[3], s["Y"][s["S"].any(1)].max() + 1)
            tmax = max(tmax, s["T"][s["S"].any(0)].max() + 1)
    tmin = float(np.min(tf_e[Mw])) - 1.0
    GX = np.arange(ext[0], ext[1], VX)
    GY = np.arange(ext[2], ext[3], VX)
    GT = np.arange(tmin, tmax, VX)
    fill = np.zeros((len(GX), len(GY), len(GT)), bool)
    col = np.clip(np.round((GX + HW) / PX - 0.5).astype(int), 0, W - 1)
    row = np.clip(np.round((HHH - GY) / PX - 0.5).astype(int), 0, Hh - 1)
    CC, RR = np.meshgrid(col, row, indexing="ij")
    G3 = GT[None, None, :]
    mw = Mw[RR, CC]
    frontT = np.where(M, tf_e + 0.05, tf_e)[RR, CC]
    fill |= mw[:, :, None] & (G3 >= frontT[:, :, None]) & (G3 <= tb_e[RR, CC][:, :, None])
    rim_body = fill.copy() if o.front_hidden else None           # the widened, deepened rim itself: always kept
    fF = fillF[RR, CC]
    lo = (tb_e - OVER)[RR, CC]
    hi = (beh_t + SINK)[RR, CC]
    fill |= fF[:, :, None] & (G3 >= lo[:, :, None]) & (G3 <= hi[:, :, None])
    for s in arms.values():
        ci = np.clip(np.round((GT - s["T"][0]) / PX).astype(int), 0, len(s["T"]) - 1)
        ri = np.clip(np.round((s["Y"][0] - GY) / PX).astype(int), 0, len(s["Y"]) - 1)
        inb = ((GY <= s["Y"][0]) & (GY >= s["Y"][-1]))[:, None] & ((GT >= s["T"][0]) & (GT <= s["T"][-1]))[None, :]
        R2, C2 = np.meshgrid(ri, ci, indexing="ij")
        fa = s["fill"][R2, C2] & inb
        xin = (s["xo"] - s["ex"])[R2, C2]
        xh = (s["xo"] - s["ex"] - s["gp"])[R2, C2]
        ax_ = s["sgn"] * GX[:, None, None]
        with np.errstate(invalid="ignore"):
            fill |= fa[None] & (ax_ <= (xin + OVER)[None]) & (ax_ >= (xh - SINK)[None])
            sa = s["S"][R2, C2] & inb
            xlim = np.where(np.isfinite(xh), xh + 0.15, -np.inf)
            xthick = (s["xo"] - np.maximum(s["ex"], ARM_MIN))[R2, C2]
            fill |= sa[None] & (ax_ <= (xin + OVER)[None]) & (ax_ >= np.maximum(xthick, xlim)[None])
    inlens = ndimage.binary_dilation(lens, iterations=2)[RR, CC]
    fill &= ~inlens[:, :, None]
    fill = ndimage.binary_closing(fill, iterations=1) | fill
    vis = None
    if o.front_hidden:
        vis = _vis_of(V, F, L, FL, np.unique(p1.reshape(Hh, W)[M]), front)
        fill = _front_clip(fill & ~rim_body, p0 + GX[0] * r + GY[0] * up + GT[0] * d, (r, up, d), vis, log,
                           "joins") | (fill & rim_body)
    Wv, ff = _mesh_fill(fill, p0 + GX[0] * r + GY[0] * up + GT[0] * d, (r, up, d))
    V2, F2, L2, ex2 = _union(V, F, L, extra, Wv, ff, FL, log)
    frame = dict(p0=p0, r=r, up=up, d=d, Mw=Mw, lens=lens, gx=gx, gy=gy, HW=HW, HH=HHH, FL=FL, vis=vis)
    return V2, F2, L2, ex2, frame


# ------------------------------------------------------------------ 2. lintel
def lintel(V, F, L, extra, fr, o, log):
    FL, p0, r, up = fr["FL"], fr["p0"], fr["r"], fr["up"]
    bv = np.array([-r[1], r[0], 0.0])
    if bv @ fr["d"] < 0:
        bv = -bv
    zv = np.array([0, 0, 1.0])
    sc = scene_of(V, F)
    nz = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])[:, 2]

    def up_hits(org, n):
        out, oo = [], org.astype(np.float32).copy()
        dirs = np.repeat([[0, 0, 1.0]], len(oo), 0).astype(np.float32)
        alive = np.ones(len(oo), bool)
        for _ in range(n):
            res = sc.run(oo, dirs, output=1)
            hit = (res["geomID"] >= 0) & alive
            pid = np.maximum(res["primID"], 0)
            zz = np.where(hit, oo[:, 2] + res["tfar"], np.inf)
            out.append((zz, hit & (nz[pid] < 0), np.where(hit, L[pid], -1)))
            alive = hit
            oo[:, 2] = np.where(hit, zz + 1e-3, oo[:, 2])
        return out

    lens = fr["lens"]
    ll, nl = ndimage.label(lens)
    ls = ndimage.sum(lens, ll, range(1, nl + 1)) * PX * PX
    done = 0
    vis = None
    if fr.get("vis") is not None:                                # --front-hidden: the silhouette of the joined frame
        iFL = np.flatnonzero(L == FL)
        dist, nn = cKDTree(V[F[iFL]].mean(1)).query(fr["vis"]["seed_c"])
        vis = _vis_of(V, F, L, FL, iFL[nn[dist < 0.3]], fr["vis"]["front"])
    slab = o.gmax_up <= 0
    for i in np.flatnonzero(ls > 12) + 1:
        Lm = ll == i
        cols = np.flatnonzero(Lm.any(0)); rws = np.flatnonzero(Lm.any(1))
        xs_ = fr["gx"][0, cols]; yc = fr["gy"][rws, 0].mean(); ytop = fr["gy"][rws, 0].max()
        S = np.arange(xs_.min() - 0.3, xs_.max() + 0.3, VX)
        B0 = yc * (up @ bv)
        B = np.arange(B0 - 5.0, B0 + 11.0, VX)
        zc = p0[2] + yc * up[2]; ztop = p0[2] + ytop * up[2]
        SS, BB = np.meshgrid(S, B, indexing="ij")
        base = p0[None] + SS.reshape(-1, 1) * r + BB.reshape(-1, 1) * bv
        base[:, 2] = 0
        oo = base.copy(); oo[:, 2] = zc + 1.0
        (u1, ent, lab1), (u2, _, _) = up_hits(oo, 2)
        cand = (ent & (lab1 == FL) & (u1 > zc + 2.0) & (u1 < ztop + 3.0)).reshape(SS.shape)
        U1 = u1.reshape(SS.shape); U2 = u2.reshape(SS.shape)
        hasc = cand.any(1)
        if hasc.sum() < 10:
            continue
        bfront = np.where(hasc, B[np.argmax(cand, 1)], np.inf)
        rimc = cand & (BB <= bfront[:, None] + 2.0)
        rimz = np.where(rimc, U1, np.inf).min(1)
        with np.errstate(invalid="ignore"):
            rimtop = np.where(rimc & np.isfinite(U2) & (U2 - U1 < 4.0), U2, -np.inf).max(1)
        bback = np.where(rimc, BB, -np.inf).max(1)
        ok = np.isfinite(rimz)
        idx = ndimage.distance_transform_edt(~ok, return_distances=False, return_indices=True)[0]
        rimz, bfront, rimtop, bback = rimz[idx], bfront[idx], rimtop[idx], bback[idx]
        k = int(o.edge / VX)
        zlin = ndimage.maximum_filter1d(rimz, 2 * k + 1, mode="nearest")
        zlin = np.maximum(ndimage.gaussian_filter1d(zlin, 0.3 / VX, mode="nearest"), zlin)
        oo = base.copy(); oo[:, 2] = np.repeat(zlin, len(B)) - 0.02
        (ua, ea, la), (ub, eb, lb), (uc, ec, lc) = up_hits(oo, 3)
        sh = SS.shape
        ua, ea, la, ub, uc, ec, lc = [a.reshape(sh) for a in (ua, ea, la, ub, uc, ec, lc)]
        behind = BB >= bfront[:, None] - 0.05
        air = ea | ~np.isfinite(ua)                              # starts in air (something above, or open sky)
        blocked = np.maximum.accumulate((~air) & behind & ((la != FL) | (BB > bfront[:, None] + 2.6)), axis=1)
        deep = BB > bfront[:, None] + o.max_depth
        col_ok = air & behind & ok[:, None] & ~blocked & ~deep
        GZ = np.arange(zlin.min() - 0.3, zlin.max() + 6.0, VX)
        G3 = GZ[None, None, :]
        if slab:
            top = np.maximum(zlin[:, None] + o.min_thick,
                             rimtop[:, None] - np.tan(np.radians(o.top_slope)) * np.maximum(0.0, BB - bback[:, None]))
            top = np.where(np.isfinite(top), top, zlin[:, None] + o.min_thick)
            top = np.minimum(top, np.where(np.isfinite(ua), ua + OVER, np.inf))
            # only where the slab reaches the face (or the rim) behind it: no loose fin
            fill = col_ok[:, :, None] & (G3 >= zlin[:, None, None]) & (G3 <= top[:, :, None])
        else:
            col_ok &= ea & (ua - zlin[:, None] < 4.0)
            fill = (col_ok & ((ua - zlin[:, None]) > 0.05))[:, :, None] & (G3 >= zlin[:, None, None]) & (G3 <= (ua + OVER)[:, :, None])
        with np.errstate(invalid="ignore"):
            slit = col_ok & ea & ec & (lc == FL) & (uc - ub < 1.5)
        fill |= slit[:, :, None] & (G3 >= (ub - OVER)[:, :, None]) & (G3 <= (uc + OVER)[:, :, None])
        kb = int(np.ceil(SINK / VX))
        back = fill.copy()
        for j in range(1, kb + 1):
            back[:, j:, :] |= fill[:, :-j, :]
        fill = back & (G3 >= zlin[:, None, None])
        fill[~ok] = False
        if vis is not None:
            fill = _front_clip(fill, p0 * [1, 1, 0] + S[0] * r + B[0] * bv + GZ[0] * zv, (r, bv, zv), vis, log, "lintel")
        if fill.sum() * VX ** 3 < 0.5:
            continue
        depth = (col_ok.sum(1) * VX)[ok]
        log(f"    lintel under lens {done + 1}: {col_ok.sum() * VX * VX:.0f} mm2 in plan, depth median "
            f"{np.median(depth):.1f} mm, {fill.sum() * VX ** 3:.1f} mm3" + (" (slab, top falls away)" if slab else ""))
        Wv, ff = _mesh_fill(fill, p0 * [1, 1, 0] + S[0] * r + B[0] * bv + GZ[0] * zv, (r, bv, zv), sigma=0.6)
        V, F, L, extra = _union(V, F, L, extra, Wv, ff, FL, log)
        sc = scene_of(V, F)
        nz = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])[:, 2]
        done += 1
    return V, F, L, extra, done


# ------------------------------------------------------------------ 3. support blockers
def blocker_faces(V, F, L, fr, below=0.6, above=4.0, side=0.5):
    """Frame-colour faces under the lens tops: from 0.6 mm below the lens-top edge to 4 mm above, rim front to face."""
    lens = fr["lens"]
    ll, nl = ndimage.label(lens)
    ls = ndimage.sum(lens, ll, range(1, nl + 1)) * PX * PX
    c = V[F].mean(1) - fr["p0"]
    x, y, t = c @ fr["r"], c @ fr["up"], c @ fr["d"]
    HW, HH = fr["HW"], fr["HH"]
    col = np.clip(((x + HW) / PX).astype(int), 0, lens.shape[1] - 1)
    sel = np.zeros(len(F), bool)
    k = int(side / PX)
    for i in np.flatnonzero(ls > 12) + 1:
        Lm = ll == i
        has = Lm.any(0)
        top = np.where(has, HH - np.argmax(Lm, 0) * PX, np.nan)
        hs = ndimage.binary_dilation(has, iterations=k)
        idx = ndimage.distance_transform_edt(~has, return_distances=False, return_indices=True)[0]
        top = top[idx]
        sel |= hs[col] & (np.abs(x) < HW) & (L == fr["FL"]) & (y > top[col] - below) & (y < top[col] + above)
    return sel & (t > -6) & (t < 12)


def export_3mf(npz, src3mf, dst3mf, block, V, F, log):
    """Export the fixed part like the source print 3MF (same palette, slots, swaps), then paint the blockers."""
    pl = json.load(open(str(src3mf) + ".placement.json"))
    cfg = json.loads(zipfile.ZipFile(src3mf).read("Metadata/project_settings.config"))
    cmd = [sys.executable, str(HERE / "export_paint.py"), str(npz), str(dst3mf), "--palette",
           ",".join(cfg["filament_colour"]), "--to-slot", ",".join(map(str, pl["to_slot"])),
           "--tilt-x", str(pl.get("tilt_x", 0.0)), "--name", Path(src3mf).stem.replace("-U1", ""), "--no-gate"]
    for s in pl.get("swaps") or []:
        if isinstance(s, str):
            cmd += ["--swap", s]
    r_ = subprocess.run(cmd, capture_output=True, text=True)
    if r_.returncode or not Path(dst3mf).is_file():
        raise SystemExit("export_paint.py failed: " + (r_.stdout + r_.stderr)[-600:])
    if block is None or not block.any():
        return 0
    off = np.array(json.load(open(str(dst3mf) + ".placement.json"))["offset"])
    zi = zipfile.ZipFile(dst3mf)
    obj = [n for n in zi.namelist() if n.startswith("3D/Objects/")][0]
    body = zi.read(obj)
    i0 = body.index(b"<vertices>"); i1 = body.index(b"</vertices>")
    vs = np.array(re.findall(rb'x="([^"]+)" y="([^"]+)" z="([^"]+)"', body[i0:i1]), float)
    parts = body[i1:].split(b"<triangle ")
    tri = np.array([re.match(rb'v1="(\d+)" v2="(\d+)" v3="(\d+)"', p).groups() for p in parts[1:]], np.int64)
    dist, nn = cKDTree(V[F].mean(1)).query(vs[tri].mean(1) - off)
    if dist.max() > 0.05:
        log(f"    WARNING: 3MF triangles do not match the part (max {dist.max():.3f} mm); blockers not painted")
        return 0
    pick = block[nn]
    for i in np.flatnonzero(pick):
        parts[i + 1] = b'paint_supports="8" ' + parts[i + 1]
    others = {n: zi.read(n) for n in zi.namelist() if n != obj}
    zi.close()
    tmp = Path(str(dst3mf) + ".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as zo:
        for n, data in others.items():
            zo.writestr(n, data)
        zo.writestr(obj, body[:i1] + b"<triangle ".join(parts))
    tmp.replace(dst3mf)
    return int(pick.sum())


# ------------------------------------------------------------------ driver
def groups_of(feats, frame_labels, radius=45.0):
    """Failing frame features -> one box per pair of glasses (features of one label within `radius`)."""
    todo = [f for f in feats if f["fail"] and f["label"] in frame_labels]
    out = []
    while todo:
        g = [todo.pop(0)]
        grew = True
        while grew:
            grew = False
            for f in todo[:]:
                if f["label"] == g[0]["label"] and min(np.linalg.norm(np.array(f["centre"]) - np.array(h["centre"])) for h in g) < radius:
                    g.append(f); todo.remove(f); grew = True
        lo = np.min([f["bbox_min"] for f in g], 0) - 2.0
        hi = np.max([f["bbox_max"] for f in g], 0) + 2.0
        out.append((g[0]["label"], np.c_[lo, hi], [f["id"] for f in g]))
    return out


def summary(rep, frame_labels):
    fr = [f for f in rep["features"] if f["label"] in frame_labels and f.get("centre_line_mm", 0) > 20]
    s = {"pass": rep["pass"], "failing": len(rep["failing"]),
         "frame_joined_pct": min([f["joined_pct"] for f in fr], default=None),
         "frame_free_span_mm": max([f["free_span_mm"] for f in fr], default=None),
         "frame_free_section_mm2": min([f.get("free_section_median_mm2", 99) for f in fr], default=None)}
    if rep.get("slice") and not rep["slice"].get("error"):
        s.update({"touch_thin": rep["slice"]["touch_thin"], "touch_free": rep["slice"]["touch_thin_free"],
                  "trapped": rep["slice"]["trapped"], "bridge_mm": rep["slice"]["longest_bridge_on_thin_mm"]})
    return s


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("part", type=Path, help="working npz (v, f, l + per-face arrays), BEFORE any earlier fuse")
    ap.add_argument("-o", "--out", type=Path, required=True, help="output folder (never the part's own folder)")
    ap.add_argument("--frame-labels", type=int, nargs="+", required=True, help="labels that are glasses frames")
    ap.add_argument("--src-3mf", type=Path, help="the part's current print 3MF (+ .placement.json): the fixed part is "
                    "exported the same way, with support blockers painted")
    ap.add_argument("--slice", action="store_true", help="gate before/after on real Orca G-code (needs --src-3mf)")
    ap.add_argument("--front", type=float, nargs=3, default=[0, -1, 0], help="rough facing direction of the figure")
    ap.add_argument("--gmax", type=float, default=1.8, help="join rims to the face within this gap, mm")
    ap.add_argument("--gmax-up", type=float, default=4.0, help="upper rims to the brow within this gap (0 = no brow "
                    "join; the lintel becomes a slab)")
    ap.add_argument("--gmax-low", type=float, default=4.0, help="lower rims to the cheek within this gap")
    ap.add_argument("--gmax-arm", type=float, default=5.0, help="arms to the head within this gap")
    ap.add_argument("--outer-free", type=float, default=0.25, help="outer fraction of each side left without joins")
    ap.add_argument("--onto", type=int, nargs="*", default=[0], help="labels a join may land on (skin)")
    ap.add_argument("--front-hidden", action="store_true",
                    help="add material only where the straight, level front view (--front) cannot see it as new: "
                         "inside the frame's own front silhouette or behind what is seen there.  Nothing appears "
                         "between brow and rim; the joins are smaller, so the gate numbers are lower")
    ap.add_argument("--no-lintel", action="store_true")
    ap.add_argument("--no-blockers", action="store_true")
    ap.add_argument("--edge", type=float, default=1.3, help="lintel: keep this far in from the lens corners, mm")
    ap.add_argument("--max-depth", type=float, default=7.0, help="lintel: at most this deep behind the rim front, mm")
    ap.add_argument("--top-slope", type=float, default=20.0, help="slab lintel: its top falls away at this angle, deg")
    ap.add_argument("--min-thick", type=float, default=0.8, help="slab lintel: never thinner than this, mm")
    ap.add_argument("--vox", type=float, default=0.2)
    o = ap.parse_args(argv)
    o.onto = list(o.onto)
    out = o.out
    out.mkdir(parents=True, exist_ok=True)
    if out.resolve() == o.part.parent.resolve():
        raise SystemExit("choose an output folder other than the part's own: this tool never writes in place")
    t0 = time.time()
    log = print
    z = dict(np.load(o.part))
    same = False                                   # is --src-3mf this very geometry?  (it may be an earlier fuse)
    if o.src_3mf and Path(str(o.src_3mf) + ".placement.json").is_file():
        same = json.load(open(str(o.src_3mf) + ".placement.json")).get("faces") == len(z["f"])
    if o.slice and not same:
        print("   (the BEFORE gate is not sliced: --src-3mf is not the geometry of this part)")
    log(f"== gate BEFORE: {o.part}")
    before = FG.run(o.part, out / "before", slice_=o.slice and same, frame_labels=o.frame_labels,
                    print_3mf=o.src_3mf, vox=o.vox, log=log)
    V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
    extra = {k: v for k, v in z.items() if k not in ("v", "f", "l") and hasattr(v, "__len__") and len(v) == len(F)}
    todo = groups_of(before["features"], o.frame_labels)
    manual = [f for f in before["features"] if f["fail"] and f["label"] not in o.frame_labels]
    block = None
    frames = []
    for FL, box, ids in todo:
        log(f"== fixing frame (label {FL}, features {ids})")
        res = fuse_pair(V, F, L, extra, FL, box, o.front, o, log)
        if res is None:
            log("    no rim found from the front: not fixed automatically")
            manual += [f for f in before["features"] if f["id"] in ids]
            continue
        V, F, L, extra, fr = res
        if not o.no_lintel:
            V, F, L, extra, n = lintel(V, F, L, extra, fr, o, log)
        frames.append(fr)
    for f in manual:
        log(f"== NOT fixed automatically: feature #{f['id']} (label {f['label']}) at {f['centre']}: " + "; ".join(f["fail"]))
        for i, t in enumerate(OPTIONS_NOT_FRAME, 1):
            log(f"     option {i}: {t}")
    if not frames:
        log("nothing was changed")
        (out / "fix.json").write_text(json.dumps({"changed": False, "before": summary(before, o.frame_labels),
                                                  "manual": [f["id"] for f in manual], "options": OPTIONS_NOT_FRAME}, indent=1))
        return 0 if before["pass"] else 1
    fixed = out / f"{o.part.stem}_fixed.npz"
    np.savez(fixed, v=V, f=F.astype(z["f"].dtype), l=L.astype(z["l"].dtype), **extra)
    if not o.no_blockers:
        block = np.zeros(len(F), bool)
        for fr in frames:
            block |= blocker_faces(V, F, L, fr)
        np.save(out / f"{o.part.stem}_blockers.npy", block)
    three = None
    if o.src_3mf:
        three = out / (o.src_3mf.stem + "_fixed.3mf")
        n = export_3mf(fixed, o.src_3mf, three, block, V, F, log)
        log(f"== wrote {three} ({n} triangles painted as support blockers)")
    log(f"== gate AFTER: {fixed}")
    after = FG.run(fixed, out / "after", slice_=o.slice and three is not None, frame_labels=o.frame_labels,
                   print_3mf=three, vox=o.vox, log=log)
    sb, sa = summary(before, o.frame_labels), summary(after, o.frame_labels)
    log("== before -> after")
    for k in sb:
        log(f"   {k:<24} {sb[k]}  ->  {sa.get(k)}")
    (out / "fix.json").write_text(json.dumps({"changed": True, "fixed_npz": str(fixed), "fixed_3mf": str(three) if three else None,
                                              "before": sb, "after": sa, "manual": [f["id"] for f in manual],
                                              "options": OPTIONS_NOT_FRAME, "seconds": round(time.time() - t0)}, indent=1))
    return 0 if after["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

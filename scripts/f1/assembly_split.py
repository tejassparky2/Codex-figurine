#!/usr/bin/env python3
"""Make a two-part split ASSEMBLABLE along one slide direction (saint | serpent fan, 2026-12-14).

A split can pass the overlap test (0.000 mm3) and still be impossible to put together: Tripo fuses touching bodies, a
distance-field split then leaves wedges of one part inside the other (saint wedges inside serpent strands: >= 257 mm3
of overlap after a 2 mm slide in every direction). B comes off A along +dir (slides on along -dir). The joint is
assemblable when, along every line parallel to dir, no A material lies after (in +dir) any B material.

Method (exact geometry, voxel decision):
  1 columns along dir on a --h grid; per column the A and B material intervals from ray parity (both parts closed);
  2 violating columns (A after B, > 0.02 mm), grown by --ring mm = the working set W;
  3 voxels of the W columns: a min-cut (PyMaxflow) labels every voxel A or B with
      - hard monotone edges along dir (once B, B to the end of the column): the cut is a height field t = s(u, w);
      - cost to change a material voxel (1, +--surf-cost on the surface), INFINITE when a surface voxel would carry a
        colour the receiving part may not print (--to-b / --to-a label lists; colour = nearest face of its part);
      - Potts smoothness --lam between neighbouring columns (smooth seams);
  4 s smoothed inside its feasible band (never crosses a material voxel's decision by more than h/2);
  5 delta regions from the height field: R_AB = W-prism beyond s, R_BA = W-prism before s (marching cubes), and
    exact manifold3d booleans: A' = (A - R_AB) u (B n R_BA), B' = (B - R_BA) u (A n R_AB). Labels carried by face_id;
    new interface faces are caps (label = nearest original face).
  6 report: moved volume and moved SURFACE area per colour, bodies, open edges, and the slide test (exact overlap of
    A' and B' moved 0.5 / 2 / 5 / 10 / 20 / 40 mm along dir).

FILL-BACK mode (owner 2026-12-14, saint + serpent: "fill it with snake back" like the Narasimha coils):
  assembly_split.py A.npz B.npz OUT_A.npz OUT_B.npz --fill-back --coils 6 [--coil-top Z] [--plinth-top Z]
  B gets a hidden core (A's rear depth map .. B's back, inside B's back silhouette closed down to the plinth) and N
  stacked ribbed oval tubes that follow A's rear outline at their height; all kept behind A along +y, exact cut vs A.

usage: assembly_split.py A.npz B.npz OUT_A.npz OUT_B.npz --dir x,y,z [--h 0.25] [--ring 2.0] [--lam 0.6]
                         [--to-b 1,3,4] [--to-a 1,3] [--surf-cost 4] [--json out.json]
npz keys: v, f, l, cap. Both parts in the assembled frame."""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import manifold3d as m3
from scipy import ndimage
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import meshops  # noqa: E402
from pin_holes import frame, mk, to_np, bodies  # noqa: E402


def column_hits(V, F, R, o, h, nu, nw):
    """ray parity hits of a closed mesh on the column grid: returns (column index, t) for every triangle crossing."""
    P = (V - o) @ R.T                                   # (u, w, t)
    T = P[F]; u = T[:, :, 0] / h - 0.5 + 1e-4 * 0.6180339; w = T[:, :, 1] / h - 0.5 + 1e-4 * 0.4142135
    i0 = np.ceil(u.min(1)).astype(np.int64); i1 = np.floor(u.max(1)).astype(np.int64)
    j0 = np.ceil(w.min(1)).astype(np.int64); j1 = np.floor(w.max(1)).astype(np.int64)
    cols, ts = [], []
    for di in range(int(max(0, (i1 - i0).max())) + 1):
        for dj in range(int(max(0, (j1 - j0).max())) + 1):
            k = np.flatnonzero((i1 - i0 >= di) & (j1 - j0 >= dj))
            if not len(k):
                continue
            ci = i0[k] + di; cj = j0[k] + dj
            x0, y0 = u[k, 0], w[k, 0]; x1, y1 = u[k, 1], w[k, 1]; x2, y2 = u[k, 2], w[k, 2]
            d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            ok = np.abs(d) > 1e-15
            a = ((y1 - y2) * (ci - x2) + (x2 - x1) * (cj - y2)) / np.where(ok, d, 1)
            b = ((y2 - y0) * (ci - x2) + (x0 - x2) * (cj - y2)) / np.where(ok, d, 1)
            c = 1 - a - b
            ins = ok & (a >= 0) & (b >= 0) & (c >= 0) & (ci >= 0) & (ci < nu) & (cj >= 0) & (cj < nw)
            if not ins.any():
                continue
            kk = k[ins]; t = a[ins] * T[kk, 0, 2] + b[ins] * T[kk, 1, 2] + c[ins] * T[kk, 2, 2]
            cols.append(ci[ins] * nw + cj[ins]); ts.append(t)
    return np.concatenate(cols), np.concatenate(ts)


def intervals(col, t, ncol):
    """sorted hits per column -> (starts, ends, column) of inside intervals; odd columns reported."""
    o = np.lexsort((t, col)); col, t = col[o], t[o]
    first = np.r_[True, col[1:] != col[:-1]]; idx = np.arange(len(col)) - np.maximum.accumulate(np.where(first, np.arange(len(col)), 0))
    cnt = np.bincount(col, minlength=ncol); odd = np.flatnonzero(cnt % 2 == 1)
    good = ~np.isin(col, odd)
    col, t, idx = col[good], t[good], idx[good]
    s = idx % 2 == 0
    return t[s], t[~s], col[s], len(odd)


def _mesh_np(M):
    o = M.to_mesh(); return np.asarray(o.vert_properties)[:, :3].astype(float), np.asarray(o.tri_verts).astype(np.int64)


def fill_back(a):
    """--fill-back: B (the back part) becomes ONE solid piece behind A along +y: a hidden core between A's rear depth
    map and B's back, plus --coils N stacked, ribbed snake-body tubes behind A (owner 2026-12-14, the Narasimha back).
    Everything is kept behind A's rear depth map (y > R(x,z) wherever a line along y meets A), so B slides off along +y
    by construction; the new solid is cut exactly against A (manifold3d), so the overlap is 0. New faces are --fill-label
    (black); the faces it shares with A are caps (the glue face). A is unchanged."""
    from skimage.measure import marching_cubes
    from skimage.draw import polygon as skpoly
    t0 = time.time(); h = a.fill_h
    A = np.load(a.a); B = np.load(a.b)
    VA, FA = A["v"].astype(float), A["f"].astype(np.int64)
    VB, FB, LB, CB = B["v"].astype(float), B["f"].astype(np.int64), B["l"].astype(np.int64), B["cap"].astype(bool)
    MA = mk(VA, FA, np.arange(len(FA))); MB = mk(VB, FB, np.arange(len(FB))); LA0 = A["l"].astype(np.int64)
    idA = int(np.asarray(MA.to_mesh().run_original_id)[0]); idB = int(np.asarray(MB.to_mesh().run_original_id)[0])
    z0 = a.plinth_top if a.plinth_top is not None else float(VB[:, 2].min())
    ztop = a.coil_top if a.coil_top is not None else z0 + 0.82 * (float(VB[:, 2].max()) - z0) * 0.56
    # grid (axis aligned: columns along y)
    x0, x1 = min(VB[:, 0].min(), VA[:, 0].min()) - 3, max(VB[:, 0].max(), VA[:, 0].max()) + 3
    ylo = float(np.percentile(VB[:, 1], 1)) - 8; yhi = max(VB[:, 1].max(), VA[:, 1].max()) + 22
    zlo, zhi = z0 - 1.0, max(ztop + 6, float(np.percentile(VB[:, 2], 60)))
    gx = np.arange(x0, x1, h); gy = np.arange(ylo, yhi, h); gz = np.arange(zlo, zhi, h)
    nx, ny, nz = len(gx), len(gy), len(gz)
    Rm = np.array([[1.0, 0, 0], [0, 0, 1.0], [0, 1.0, 0]])                  # world -> (x, z, y)
    o = np.array([gx[0] - h / 2, gy[0] - h / 2, gz[0] - h / 2]); ncol = nx * nz
    rear = np.full(ncol, -np.inf); rearO = np.full(ncol, -np.inf); bback = np.full(ncol, -np.inf); bfront = np.full(ncol, np.inf)
    OBS = []
    for q in (a.obstacles.split(",") if a.obstacles else []):
        zq = np.load(q); OBS.append((zq["v"].astype(float), zq["f"].astype(np.int64)))
    MO = None
    for Vq, Fq in OBS:
        mq = mk(Vq, Fq, np.arange(len(Fq))); MO = mq if MO is None else MO + mq
    for Vx, Fx, kind in [(VA, FA, "A"), (VB, FB, "B")] + [(Vq, Fq, "O") for Vq, Fq in OBS]:
        oc = np.array([o[0], o[2], o[1]]) @ Rm                                 # column_hits uses (V - o) @ R.T
        cc, tt = column_hits(Vx, Fx, Rm, np.array([o[0], o[1], o[2]]), h, nx, nz)
        s_, e_, k_, odd = intervals(cc, tt + o[1], ncol)
        if kind == "A": np.maximum.at(rear, k_, e_)
        elif kind == "O": np.maximum.at(rearO, k_, e_)
        else: np.maximum.at(bback, k_, e_); np.minimum.at(bfront, k_, s_)
    rear = rear.reshape(nx, nz); bback = bback.reshape(nx, nz); bfront = bfront.reshape(nx, nz)
    hasA = np.isfinite(rear); hasB = np.isfinite(bback); rearO = rearO.reshape(nx, nz)
    # A material BEHIND B material along +y (B wraps A): it goes to B (hidden between B and the new back; any of its
    # surface that stays visible is reported by colour). Region = {y > B's front} on those columns (dilated 2 cells).
    viol = hasA & hasB & (rear > bfront + 0.02)
    rep0 = {"A_behind_B_columns": int(viol.sum())}
    MOVE = None
    if viol.any():
        bfe = ndimage.grey_erosion(np.where(hasB, bfront, 1e9), size=7)        # B's front, min over +-3 columns
        vd = ndimage.binary_dilation(viol, iterations=3) & (bfe < 1e8)          # also just below/beside B's edge
        bf = np.where(vd, bfe, np.nan)
        Yg = gy[None, :, None]
        fld = np.where(vd[:, None, :], np.minimum(Yg - bf[:, None, :], gy[-2] - Yg), -9.0).astype(np.float32)
        fld = np.nan_to_num(fld, nan=-9.0)
        fld[0] = fld[-1] = -9; fld[:, 0] = fld[:, -1] = -9; fld[:, :, 0] = fld[:, :, -1] = -9
        vv_, ff_, _, _ = marching_cubes(fld, 0.0, spacing=(h, h, h)); vv_ = vv_ + np.array([gx[0], gy[0], gz[0]])
        Mreg = m3.Manifold(m3.Mesh(vert_properties=np.array(vv_, np.float32), tri_verts=np.array(ff_[:, ::-1], np.uint32)))
        if Mreg.volume() <= 0: Mreg = m3.Manifold(m3.Mesh(vert_properties=np.array(vv_, np.float32), tri_verts=np.array(ff_, np.uint32)))
        MOVE = MA ^ Mreg
        rep0["A_moved_to_B_mm3"] = round(MOVE.volume(), 2)
        MA = MA - Mreg
        rear = np.where(viol, np.minimum(rear, bfront), rear)
        print("moved", rep0, f"{time.time()-t0:.0f}s", flush=True)
    GXc, GZc = np.meshgrid(gx, gz, indexing="ij")
    # core region: B's back silhouette closed down to the plinth top (fill the holes it encloses)
    floor = (GZc < z0 + 1.0) & (GXc > VB[:, 0].min()) & (GXc < VB[:, 0].max())
    band = np.zeros_like(floor)
    if a.coils:   # the coil stack closes the bay between the top coil and B (hood) from below; the band itself is
        band = (GZc >= z0) & (GZc <= ztop + 1.0) & (GXc > VB[:, 0].min() + 2) & (GXc < VB[:, 0].max() - 2)   # coils
    Om0 = ndimage.binary_fill_holes(ndimage.binary_closing(hasB | floor, iterations=int(1.0 / h)))
    Om = ndimage.binary_fill_holes(ndimage.binary_closing(hasB | floor | band, iterations=int(1.0 / h))) & (Om0 | ~band)
    Om &= (GZc >= z0) & ~((GZc < z0 + 1.0) & ~hasB)
    # back plane: B's back where B is, harmonic fill elsewhere in the core region
    yb = np.where(hasB, bback, np.nan); known = hasB & Om
    fillm = Om & ~hasB
    if fillm.any():
        from scipy.sparse import coo_matrix
        from scipy.sparse.linalg import spsolve
        idxm = -np.ones(fillm.shape, np.int64); idxm[fillm] = np.arange(fillm.sum())
        rows, cols, vals = [], [], []; rhs = np.zeros(fillm.sum())
        ii, jj = np.nonzero(fillm)
        diag = np.zeros(len(ii))
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            i2, j2 = np.clip(ii + di, 0, nx - 1), np.clip(jj + dj, 0, nz - 1)
            inn = fillm[i2, j2]; kn = known[i2, j2] & ~inn
            rows.append(idxm[ii[inn], jj[inn]]); cols.append(idxm[i2[inn], j2[inn]]); vals.append(-np.ones(inn.sum()))
            rhs[idxm[ii[kn], jj[kn]]] += bback[i2[kn], j2[kn]]
            diag += inn | kn
        diag = diag + 1e-4; rhs += 1e-4 * float(np.nanmedian(bback[known])) if known.any() else 0.0
        M_ = coo_matrix((np.r_[np.concatenate(vals), diag], (np.r_[np.concatenate(rows), np.arange(len(ii))], np.r_[np.concatenate(cols), np.arange(len(ii))])), shape=(len(ii), len(ii))).tocsr()
        yb[fillm] = spsolve(M_, rhs)
    yb = np.where(Om, yb, np.nan)
    yf = np.where(hasA, rear, np.where(np.isfinite(yb), yb - a.panel, np.nan))
    yb = np.where(np.isfinite(yb) & np.isfinite(yf), np.maximum(yb, yf + a.panel), yb)   # never thinner than --panel (no see-through)
    rep = {"mode": "fill-back +y", "grid_h_mm": h, "plinth_top_z": round(z0, 2), "coil_top_z": round(ztop, 2),
           "core_columns_mm2": round(float(Om.sum() * h * h), 1), **rep0}
    # 3D field (> 0 inside): core
    Y = gy[None, :, None]
    core = np.minimum(Y - yf[:, None, :], yb[:, None, :] - Y)
    core = np.where(np.isfinite(core), core, -9.0).astype(np.float32)
    PHI = core
    # coils
    if a.coils:
        N = a.coils; Hc = (ztop - z0) / N; b_ = Hc / 2 * 1.03; a_ = b_ / a.coil_ratio; c_ = a.coil_inset * a_
        xs = VA[:, 0]; plinth = VA[VA[:, 2] < z0 - 0.5]
        xlim = (float(plinth[:, 0].min()) + a_ * 0.6, float(plinth[:, 0].max()) - a_ * 0.6) if len(plinth) else (x0, x1)
        GXp, GYp = np.meshgrid(gx, gy, indexing="ij")
        rep["coils"] = {"n": N, "height_mm": round(2 * b_, 2), "depth_mm": round(2 * a_, 2), "levels_z": []}
        for k in range(N):
            zk = z0 + (k + 0.5) * Hc
            m2 = np.zeros((nx, ny), bool)
            for poly in MA.slice(float(zk)).to_polygons():
                P_ = np.asarray(poly); rr, cc2 = skpoly((P_[:, 0] - gx[0]) / h, (P_[:, 1] - gy[0]) / h, (nx, ny)); m2[rr, cc2] ^= True
            m2 = ndimage.binary_fill_holes(ndimage.binary_closing(m2, iterations=int(3.0 / h)))
            if not m2.any(): continue
            D = ndimage.distance_transform_edt(~m2) * h - ndimage.distance_transform_edt(m2) * h
            ymax_k = float(gy[np.nonzero(m2.any(0))[0].max()])
            ysplit = ymax_k - a.coil_wrap
            taper = np.sqrt(np.clip((GYp - ysplit) / 4.0, 0, 1) * np.clip((GXp - xlim[0]) / 4.0, 0, 1) * np.clip((xlim[1] - GXp) / 4.0, 0, 1))
            aeff = np.maximum(a_ * taper, 1e-3)
            # ribs: along-path coordinate ~ x on the back, + the wrap length on the sides
            spath = GXp + np.sign(GXp) * np.clip(ymax_k - GYp, 0, None)
            rib = 1.0 - (a.rib_depth / max(a_, b_)) * (0.5 + 0.5 * np.cos(2 * np.pi * spath / a.rib_pitch))
            zz = (gz[None, None, :] - zk) / b_
            q = ((D - c_) / aeff)[:, :, None] ** 2 + zz ** 2
            fk = ((rib[:, :, None] - np.sqrt(q)) * min(a_, b_)).astype(np.float32)
            fk[(taper <= 0)[:, :, None].repeat(nz, 2)] = -9.0
            PHI = np.maximum(PHI, fk)
            rep["coils"]["levels_z"].append(round(zk, 2))
    # keep everything behind A along +y
    dx_, dz_ = (int(q) for q in a.rear_dilate.split(","))
    rc = np.where(hasA, rear, -1e9); rc = ndimage.grey_dilation(rc, size=(dx_, dz_)) + a.fill_margin
    hasAc = ndimage.binary_dilation(hasA, iterations=1) if max(dx_, dz_) > 1 else hasA
    allow = np.where(hasAc[:, None, :], Y - rc[:, None, :], 9.0).astype(np.float32)
    hasO = np.isfinite(rearO)
    if hasO.any(): allow = np.minimum(allow, np.where(hasO[:, None, :], Y - rearO[:, None, :], 9.0).astype(np.float32))
    PHI = np.minimum(PHI, allow)
    PHI[0] = PHI[-1] = -9; PHI[:, 0] = PHI[:, -1] = -9; PHI[:, :, 0] = PHI[:, :, -1] = -9
    print("field", PHI.shape, f"{time.time()-t0:.0f}s", flush=True)
    vv, ff, _, _ = marching_cubes(PHI, 0.0, spacing=(h, h, h))
    vv = vv + np.array([gx[0], gy[0], gz[0]])
    Fm = m3.Manifold(m3.Mesh(vert_properties=np.array(vv, np.float32), tri_verts=np.array(ff[:, ::-1], np.uint32)))
    if Fm.volume() < 0 or Fm.is_empty():
        Fm = m3.Manifold(m3.Mesh(vert_properties=np.array(vv, np.float32), tri_verts=np.array(ff, np.uint32)))
    rep["filler_raw_mm3"] = round(Fm.volume(), 1)
    pa = MA.decompose()
    if len(pa) > 1:
        va = [p_.volume() for p_ in pa]; ka = int(np.argmax(va))
        frag = [p_ for i_, p_ in enumerate(pa) if i_ != ka]
        rep["A_fragments_to_B_mm3"] = round(float(sum(va) - va[ka]), 2)
        for p_ in frag: MOVE = p_ if MOVE is None else MOVE + p_
        MA = pa[ka]
    Fm = Fm - MA
    # exact slide safety: remove filler that lies in front of A along +y between grid columns (A swept back by t)
    for t_ in (float(q) for q in a.sweep.split(",") if q):
        Fm = Fm - MA.translate([0.0, -t_, 0.0])
    if MO is not None:
        Fm = Fm - MO
        for t_ in (float(q) for q in a.sweep.split(",") if q): Fm = Fm - MO.translate([0.0, -t_, 0.0])
    print("swept", f"{time.time()-t0:.0f}s", flush=True)
    S2 = MB + Fm
    if MOVE is not None: S2 = S2 + MOVE
    if MO is not None:
        rep["B_overlap_obstacles_before_mm3"] = round(abs((S2 ^ MO).volume()), 2); S2 = S2 - MO
    parts = S2.decompose(); vols = [p.volume() for p in parts]
    keep = int(np.argmax(vols)); rep["bodies_before_clean"] = len(parts)
    rep["dropped_fragments_mm3"] = round(float(sum(vols) - vols[keep]), 2)
    S2 = parts[keep]
    v, f, fid, orig = to_np(S2)
    l = np.full(len(f), a.fill_label, np.int64); cap = np.zeros(len(f), bool)
    mB = orig == idB; mA = orig == idA
    l[mB] = LB[np.clip(fid[mB], 0, len(LB) - 1)]; cap[mB] = CB[np.clip(fid[mB], 0, len(CB) - 1)]
    # faces from A's surface: on A's new surface = the glue face (cap); elsewhere = moved A surface still visible
    VA2, FA2 = _mesh_np(MA)
    from pin_holes import Surf
    if mA.any():
        sgA = Surf(VA2, FA2); dA_ = np.abs(sgA.sd(v[f[mA]].mean(1), k=6))
        glue = np.zeros(len(f), bool); glue[np.flatnonzero(mA)[dA_ < 0.01]] = True
        # B faces facing A across the kept gap are glue faces too
        nB = np.flatnonzero(~mA); cB_ = v[f[nB]].mean(1)
        nearB = cKDTree(VA2[FA2].mean(1)).query(cB_, distance_upper_bound=1.0, workers=-1)[0] < 1.0
        idq = nB[nearB]
        if len(idq): glue[idq[np.abs(sgA.sd(v[f[idq]].mean(1), k=6)) < a.fill_margin + 0.06]] = True
        vis = mA & ~glue
        l[vis] = LA0[np.clip(fid[vis], 0, len(LA0) - 1)]
        cap[glue] = True
        arv = meshops.face_areas(v, f)
        rep["moved_A_surface_visible_mm2_by_label"] = {int(k): round(float(arv[vis & (l == k)].sum()), 2) for k in np.unique(l[vis])}
        if a.b_colours:
            okc = [int(q) for q in a.b_colours.split(",")]
            bad = vis & ~np.isin(l, okc)
            rep["moved_visible_recoloured_to_fill_mm2_by_label"] = {int(k): round(float(arv[bad & (l == k)].sum()), 2) for k in np.unique(l[bad])}
            l[bad] = a.fill_label
        mA = glue
    nb, oe, nm = bodies(f, len(v))
    ar = meshops.face_areas(v, f)
    rep["B_out"] = {"faces": int(len(f)), "bodies": nb, "open_edges": oe, "nonmanifold_edges": nm, "volume_mm3": round(S2.volume(), 1),
                    "bbox_mm": np.ptp(v, 0).round(2).tolist(), "glue_face_mm2": round(float(ar[mA].sum()), 1),
                    "new_visible_mm2_by_label": {int(k): round(float(ar[(~mB) & (~mA) & (l == k)].sum()), 1) for k in np.unique(l[(~mB) & (~mA)])},
                    "visible_labels_mm2": {int(k): round(float(ar[(l == k) & ~cap].sum()), 1) for k in np.unique(l[~cap])}}
    # A: geometry minus the moved part; labels by face_id; faces on the glue face become caps
    vA, fA, fidA, origA = to_np(MA)
    LA2 = np.where(origA == idA, LA0[np.clip(fidA, 0, len(LA0) - 1)], a.fill_label).astype(np.int64)
    CA2 = np.where(origA == idA, A["cap"].astype(bool)[np.clip(fidA, 0, len(LA0) - 1)], True)
    LA2 = np.where(origA == idA, LA2, LA0[cKDTree(VA[FA].mean(1)).query(vA[fA].mean(1), workers=-1)[1]])  # cut faces: nearest colour (hidden)
    if mA.any():
        sg = Surf(v, f[mA]); cA_ = vA[fA].mean(1)
        near = cKDTree(v[f[mA]].mean(1)).query(cA_, distance_upper_bound=1.0, workers=-1)[0] < 1.0
        dd = np.full(len(fA), np.inf); idn = np.flatnonzero(near)
        if len(idn): dd[idn] = np.abs(sg.sd(cA_[idn], k=6))
        CA2 |= dd < a.fill_margin + 0.06
        rep["A_glue_faces_mm2"] = round(float(meshops.face_areas(vA, fA)[dd < a.fill_margin + 0.06].sum()), 1)
    nbA, oeA, nmA = bodies(fA, len(vA))
    rep["A_out"] = {"faces": int(len(fA)), "bodies": nbA, "open_edges": oeA, "volume_mm3": round(MA.volume(), 1)}
    sl = {}
    for mv in (0.5, 2.0, 5.0, 10.0, 15.0, 30.0):
        sl[f"{mv}mm"] = round(abs((MA ^ S2.translate([0.0, mv, 0.0])).volume()), 3)
    ov = (MA ^ S2.translate([0.0, 2.0, 0.0])).decompose()
    rep["slide_collisions_at_2mm"] = sorted([{"mm3": round(q_.volume(), 3), "at_xyz": np.round(_mesh_np(q_)[0].mean(0), 1).tolist()} for q_ in ov if q_.volume() > 0.05], key=lambda d: -d["mm3"])[:8]
    rep["slide_overlap_mm3"] = sl; rep["overlap_at_rest_mm3"] = round(abs((MA ^ S2).volume()), 4)
    rep["assemblable"] = bool(max(sl.values()) <= 0.5)
    np.savez(a.out_b, v=v, f=f.astype(np.int32), l=l.astype(np.int8), cap=cap)
    np.savez(a.out_a, v=vA, f=fA.astype(np.int32), l=LA2.astype(np.int8), cap=CA2)
    rep["seconds"] = round(time.time() - t0, 1)
    print(json.dumps(rep, indent=1))
    if a.json: json.dump(rep, open(a.json, "w"), indent=1)
    return 0 if rep["assemblable"] and nb == 1 and oe == 0 else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("a"); ap.add_argument("b"); ap.add_argument("out_a"); ap.add_argument("out_b")
    ap.add_argument("--dir", default="0,1,0"); ap.add_argument("--h", type=float, default=0.25)
    ap.add_argument("--ring", type=float, default=2.0); ap.add_argument("--lam", type=float, default=0.6)
    ap.add_argument("--to-b", default="1,3,4"); ap.add_argument("--to-a", default="1,3")
    ap.add_argument("--surf-cost", type=float, default=4.0); ap.add_argument("--json")
    ap.add_argument("--dry", action="store_true", help="only count the violations")
    ap.add_argument("--soft", type=float, default=0.0, help="if the colour rules make it infeasible: re-cut with this "
                    "finite cost per forbidden voxel and REPORT which colours would have to move where (outputs are a "
                    "proposal, not printable as-is)")
    ap.add_argument("--fill-back", action="store_true", help="B becomes one solid back piece behind A along +y (core + "
                    "optional --coils); A unchanged. Joint slides along +y by construction.")
    ap.add_argument("--coils", type=int, default=0, help="number of stacked snake-body coils behind A (0 = plain core)")
    ap.add_argument("--plinth-top", type=float, default=None, help="z where the coils start (default: B's lowest z)")
    ap.add_argument("--coil-top", type=float, default=None, help="z of the top coil's top")
    ap.add_argument("--coil-ratio", type=float, default=0.75, help="coil height / depth")
    ap.add_argument("--coil-inset", type=float, default=0.3, help="coil centre offset from A's outline, x half-depth")
    ap.add_argument("--coil-wrap", type=float, default=8.0, help="how far (mm) the coils wrap forward round A's sides")
    ap.add_argument("--rib-pitch", type=float, default=2.5); ap.add_argument("--rib-depth", type=float, default=0.4)
    ap.add_argument("--panel", type=float, default=3.0, help="core thickness where no line meets A")
    ap.add_argument("--fill-margin", type=float, default=0.0, help="gap kept behind A's rear (mm)")
    ap.add_argument("--b-colours", default="", help="labels B may carry (e.g. 1,3,4): moved A faces left visible on B "
                    "with any other label take --fill-label (reported per label)")
    ap.add_argument("--obstacles", default="", help="other parts mounted on A first (e.g. pot.npz): the filler stays "
                    "behind them along +y and B is cut clear of them")
    ap.add_argument("--rear-dilate", default="1,1", help="grey dilation (x,z cells) of A's rear map: conservative but leaves "
                    "glue gaps on slopes; default none (exact contact + --sweep)")
    ap.add_argument("--sweep", default="0.1,0.2,0.4,0.8,1.6,3.2,6.4", help="A translated by -t along y and subtracted "
                    "from the filler: exact removal of filler slivers in front of A")
    ap.add_argument("--fill-h", type=float, default=0.3); ap.add_argument("--fill-label", type=int, default=4)
    a = ap.parse_args(); t0 = time.time()
    if a.fill_back:
        return fill_back(a)
    import maxflow
    d = np.array([float(x) for x in a.dir.split(",")]); d /= np.linalg.norm(d)
    u_, w_, _ = frame(d); R = np.c_[u_, w_, d].T                      # world -> (u, w, t)
    A = np.load(a.a); B = np.load(a.b); h = a.h
    VA, FA, LA, CA = A["v"].astype(float), A["f"].astype(np.int64), A["l"].astype(np.int64), A["cap"].astype(bool)
    VB, FB, LB, CB = B["v"].astype(float), B["f"].astype(np.int64), B["l"].astype(np.int64), B["cap"].astype(bool)
    P = np.vstack([VA, VB]) @ R.T; o3 = P.min(0) - 2 * h; o = o3 @ R              # grid origin (world)
    nu, nw = int(np.ceil((P[:, 0].max() - o3[0]) / h)) + 2, int(np.ceil((P[:, 1].max() - o3[1]) / h)) + 2
    ncol = nu * nw
    rep = {"dir": d.round(4).tolist(), "h_mm": h, "grid_cols": [nu, nw]}
    ca, ta = column_hits(VA, FA, R, o, h, nu, nw); cb, tb = column_hits(VB, FB, R, o, h, nu, nw)
    sA, eA, kA, oddA = intervals(ca, ta, ncol); sB, eB, kB, oddB = intervals(cb, tb, ncol)
    rep["odd_columns_A_B"] = [oddA, oddB]
    lastA = np.full(ncol, -np.inf); np.maximum.at(lastA, kA, eA)
    firstB = np.full(ncol, np.inf); np.minimum.at(firstB, kB, sB)
    viol = (firstB < lastA - 0.02)
    # violating volume per column: A length after firstB
    vlen = np.zeros(ncol); m = viol[kA]
    np.add.at(vlen, kA[m], np.clip(eA[m] - np.maximum(sA[m], firstB[kA[m]]), 0, None))
    rep["violating_columns"] = int(viol.sum()); rep["A_after_B_volume_mm3"] = round(float(vlen.sum() * h * h), 2)
    print(json.dumps(rep), f"{time.time()-t0:.0f}s", flush=True)
    if a.dry or not viol.any():
        if a.json: json.dump(rep, open(a.json, "w"), indent=1)
        return 0
    V2 = viol.reshape(nu, nw)
    ring = int(np.ceil(a.ring / h)); W2 = ndimage.binary_dilation(V2, iterations=ring)
    Wc = np.flatnonzero(W2.ravel()); nW = len(Wc)
    # t range of the working columns
    inW = np.zeros(ncol, bool); inW[Wc] = True
    tlo = min(sA[inW[kA]].min() if inW[kA].any() else np.inf, sB[inW[kB]].min() if inW[kB].any() else np.inf) - 2 * h
    thi = max(eA[inW[kA]].max() if inW[kA].any() else -np.inf, eB[inW[kB]].max() if inW[kB].any() else -np.inf) + 2 * h
    nt = int(np.ceil((thi - tlo) / h)) + 1
    rep["working_columns"] = nW; rep["voxels"] = int(nW * nt)
    print("W", nW, "nt", nt, "voxels", nW * nt, flush=True)
    pos = -np.ones(ncol, np.int64); pos[Wc] = np.arange(nW)
    occ = np.zeros((nW, nt), np.int8)                                     # 0 air, 1 A, 2 B
    for s_, e_, k_, lab in ((sA, eA, kA, 1), (sB, eB, kB, 2)):
        m = inW[k_]
        for s1, e1, p1 in zip(s_[m], e_[m], pos[k_[m]]):
            i0 = int(np.ceil((s1 - tlo) / h - 0.5)); i1 = int(np.floor((e1 - tlo) / h - 0.5))
            if i1 >= i0: occ[p1, max(i0, 0):min(i1 + 1, nt)] = lab
    # surface voxels + colours (nearest face of their own part)
    ci, cj = np.divmod(Wc, nw)
    air = occ == 0
    nb_air = np.zeros_like(air)
    nb_air[:, 1:] |= air[:, :-1]; nb_air[:, :-1] |= air[:, 1:]
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        q = pos[np.clip((ci + di), 0, nu - 1) * nw + np.clip(cj + dj, 0, nw - 1)]
        okq = q >= 0
        nb_air[okq] |= air[q[okq]]
    surf = (occ > 0) & nb_air
    allowB = set(int(x) for x in a.to_b.split(",")); allowA = set(int(x) for x in a.to_a.split(","))
    INF = 1e9
    cost_ch = np.where(occ > 0, 1.0, 0.0) + np.where(surf, a.surf_cost, 0.0)
    forb = np.zeros_like(surf)
    for lab, Vx, Fx, Lx, Cx, allow in ((1, VA, FA, LA, CA, allowB), (2, VB, FB, LB, CB, allowA)):
        pp, it = np.nonzero(surf & (occ == lab))
        if not len(pp): continue
        X = np.c_[(ci[pp] + 0.5) * h, (cj[pp] + 0.5) * h, tlo + (it + 0.5) * h] @ R + o
        vis = ~Cx; cen = Vx[Fx[vis]].mean(1); lab_near = Lx[vis][cKDTree(cen).query(X, workers=-1)[1]]
        bad = ~np.isin(lab_near, list(allow)); forb[pp[bad], it[bad]] = True
    rep["forbidden_surface_voxels"] = int(forb.sum())
    # graph
    n = nW * nt; idx = np.arange(n).reshape(nW, nt)
    e1 = idx[:, 1:].ravel(); e0 = idx[:, :-1].ravel()                     # monotone: B at t => B at t+1 (edge t+1 -> t, INF)
    def cut(fcost):
        g = maxflow.Graph[float](n, n * 4); g.add_nodes(n)
        cB = np.where(occ == 1, np.where(forb, fcost, cost_ch), 0.0)
        cA = np.where(occ == 2, np.where(forb, fcost, cost_ch), 0.0)
        cA[:, -1] = INF; cB[:, 0] = INF
        g.add_grid_tedges(idx.ravel(), cB.ravel(), cA.ravel())
        g.add_edges(e1, e0, np.full(len(e1), INF), np.zeros(len(e1)))
        for p1, p2 in smooth_pairs:
            g.add_edges(p1, p2, np.full(len(p1), a.lam), np.full(len(p1), a.lam))
        return g.maxflow(), g.get_grid_segments(idx.ravel()).reshape(nW, nt)
    smooth_pairs = []
    for di, dj in ((1, 0), (0, 1)):
        q = pos[np.clip(ci + di, 0, nu - 1) * nw + np.clip(cj + dj, 0, nw - 1)]
        okq = (q >= 0) & (ci + di < nu) & (cj + dj < nw)
        smooth_pairs.append((idx[np.flatnonzero(okq)].ravel(), idx[q[okq]].ravel()))
    flow, lab = cut(INF)                                                  # lab True = B
    rep["maxflow"] = round(float(flow), 2)
    if flow >= INF / 2:
        rep["result"] = "INFEASIBLE: the colour rules leave no assemblable cut (forbidden voxels must move)"
        if a.soft <= 0:
            print(json.dumps(rep, indent=1))
            if a.json: json.dump(rep, open(a.json, "w"), indent=1)
            return 2
        flow, lab = cut(a.soft); rep["soft_cost"] = a.soft; rep["soft_maxflow"] = round(float(flow), 2)
        # what would have to move against the colour rules: per side and colour, area ~ voxels * h^2, and where
        mv = []
        for side, lab_side, Lx, Vx, Fx, Cx, cond in (("saint->serpent", 1, LA, VA, FA, CA, lab), ("serpent->saint", 2, LB, VB, FB, CB, ~lab)):
            pp, it = np.nonzero(forb & (occ == lab_side) & cond)
            if not len(pp): continue
            X = np.c_[(ci[pp] + 0.5) * h, (cj[pp] + 0.5) * h, tlo + (it + 0.5) * h] @ R + o
            vis = ~Cx; cen = Vx[Fx[vis]].mean(1); ln = Lx[vis][cKDTree(cen).query(X, workers=-1)[1]]
            for k in np.unique(ln):
                Xk = X[ln == k]
                cells = np.floor(Xk / 5.0).astype(int); uc, inv, cnt = np.unique(cells, axis=0, return_inverse=True, return_counts=True)
                top = np.argsort(-cnt)[:6]
                mv.append({"move": side, "label": int(k), "area_mm2_approx": round(float(len(Xk) * h * h), 1),
                           "where_5mm_cells_xyz": [[*(np.round(Xk[inv.ravel() == t].mean(0), 1).tolist()), int(cnt[t])] for t in top]})
        rep["forbidden_moves"] = mv
    else:
        rep["result"] = "feasible"
    sidx = np.argmax(lab, axis=1)                                          # first B voxel per column
    mvAB = (occ == 1) & lab; mvBA = (occ == 2) & ~lab
    rep["moved_A_to_B_mm3"] = round(float(mvAB.sum() * h ** 3), 2); rep["moved_B_to_A_mm3"] = round(float(mvBA.sum() * h ** 3), 2)
    rep["moved_surface_voxels_A_to_B"] = int((mvAB & surf).sum()); rep["moved_surface_voxels_B_to_A"] = int((mvBA & surf).sum())
    print("cut", json.dumps({k: rep[k] for k in ("maxflow", "moved_A_to_B_mm3", "moved_B_to_A_mm3")}), f"{time.time()-t0:.0f}s", flush=True)
    # height field s on the W footprint (u, w grid), smoothed inside its feasible band
    S = np.full((nu, nw), np.nan); S.ravel()[Wc] = tlo + sidx * h                  # boundary between voxel sidx-1 and sidx
    lastAv = np.where((occ == 1) & ~lab, np.arange(nt)[None], -1).max(1)
    firstBv = np.where((occ == 2) | ((occ == 1) & lab), np.arange(nt)[None], nt).min(1)
    lo = tlo + (lastAv + 1) * h - 0.5 * h; hi = tlo + firstBv * h + 0.5 * h
    LO = np.full((nu, nw), -np.inf); HI = np.full((nu, nw), np.inf); LO.ravel()[Wc] = lo; HI.ravel()[Wc] = hi
    Wm = W2
    Sf = np.where(Wm, S, 0.0)
    for _ in range(30):
        num = ndimage.gaussian_filter(np.where(Wm, Sf, 0.0), 1.0); den = ndimage.gaussian_filter(Wm.astype(float), 1.0)
        Sf = np.where(Wm, np.clip(num / np.maximum(den, 1e-9), LO, HI), 0.0)
    # delta regions by marching cubes over the W bbox
    from skimage.measure import marching_cubes
    ii, jj = np.nonzero(Wm); bi0, bi1, bj0, bj1 = ii.min() - 2, ii.max() + 3, jj.min() - 2, jj.max() + 3
    sub = Sf[bi0:bi1, bj0:bj1]; wsub = Wm[bi0:bi1, bj0:bj1]
    tt = tlo - h + np.arange(nt + 3) * h
    regs = {}
    for name, sign in (("AB", 1.0), ("BA", -1.0)):
        fld = np.clip(sign * (tt[None, None, :] - sub[:, :, None]), -h, h)  # > 0 inside the region
        fld = np.where(wsub[:, :, None], fld, -h)                           # outside W: not in the region
        fld[:, :, 0] = -h; fld[:, :, -1] = -h; fld[0] = -h; fld[-1] = -h; fld[:, 0] = -h; fld[:, -1] = -h
        vv, ff, _, _ = marching_cubes(fld.astype(np.float32), 0.0, spacing=(h, h, h))
        vv = vv + np.array([(bi0 + 0.5) * h, (bj0 + 0.5) * h, tt[0]])
        Xw = vv @ R + o
        regs[name] = m3.Manifold(m3.Mesh(vert_properties=np.array(Xw, np.float32), tri_verts=np.array(ff[:, ::-1], np.uint32)))
        if regs[name].volume() < 0:
            regs[name] = m3.Manifold(m3.Mesh(vert_properties=np.array(Xw, np.float32), tri_verts=np.array(ff, np.uint32)))
        rep[f"R_{name}_volume_mm3"] = round(regs[name].volume(), 2)
    MA = mk(VA, FA, np.arange(len(FA))); MB = mk(VB, FB, np.arange(len(FB)))
    idA = int(np.asarray(MA.to_mesh().run_original_id)[0]); idB = int(np.asarray(MB.to_mesh().run_original_id)[0])
    A2 = (MA - regs["AB"]) + (MB ^ regs["BA"]); B2 = (MB - regs["BA"]) + (MA ^ regs["AB"])
    out = {}
    cenA, cenB = VA[FA].mean(1), VB[FB].mean(1)
    allc = np.vstack([cenA, cenB]); alll = np.r_[LA, LB]; T_all = cKDTree(allc)
    for tag, M2 in (("A", A2), ("B", B2)):
        v, f, fid, orig = to_np(M2)
        l = np.full(len(f), -1, np.int64); cap = np.zeros(len(f), bool)
        mA = orig == idA; mB = orig == idB
        l[mA] = LA[np.clip(fid[mA], 0, len(LA) - 1)]; cap[mA] = CA[np.clip(fid[mA], 0, len(CA) - 1)]
        l[mB] = LB[np.clip(fid[mB], 0, len(LB) - 1)]; cap[mB] = CB[np.clip(fid[mB], 0, len(CB) - 1)]
        new = ~(mA | mB); c2 = v[f].mean(1)
        l[new] = alll[T_all.query(c2[new], workers=-1)[1]]; cap[new] = True
        nb, oe, nm = bodies(f, len(v))
        out[tag] = (v, f, l, cap, mA, mB)
        ar = meshops.face_areas(v, f)
        rep[f"{tag}_check"] = {"faces": int(len(f)), "bodies": nb, "open_edges": oe, "nonmanifold_edges": nm, "volume_mm3": round(M2.volume(), 1),
                               "colours_mm2_noncap": {int(k): round(float(ar[(l == k) & ~cap].sum()), 1) for k in np.unique(l)}}
    # surface that changed part (non-cap faces of B that came from A and vice versa), per colour
    for tag, src, other in (("B", "A", "mA"), ("A", "B", "mB")):
        v, f, l, cap, mA, mB = out[tag]; mm = (mA if src == "A" else mB) & ~cap; ar = meshops.face_areas(v, f)
        rep[f"surface_moved_{src}_to_{tag}_mm2"] = {int(k): round(float(ar[mm & (l == k)].sum()), 2) for k in np.unique(l[mm])}
    sl = {}
    for mv in (0.5, 2.0, 5.0, 10.0, 20.0, 40.0):
        sl[f"{mv}mm"] = round(abs((A2 ^ B2.translate((mv * d).tolist())).volume()), 3)
    ov = (MA ^ S2.translate([0.0, 2.0, 0.0])).decompose()
    rep["slide_collisions_at_2mm"] = sorted([{"mm3": round(q_.volume(), 3), "at_xyz": np.round(_mesh_np(q_)[0].mean(0), 1).tolist()} for q_ in ov if q_.volume() > 0.05], key=lambda d: -d["mm3"])[:8]
    rep["slide_overlap_mm3"] = sl; rep["assemblable"] = bool(max(sl.values()) <= 0.5)
    rep["overlap_at_rest_mm3"] = round(abs((A2 ^ B2).volume()), 4)
    for tag, path in (("A", a.out_a), ("B", a.out_b)):
        v, f, l, cap, _, _ = out[tag]
        np.savez(path, v=v, f=f.astype(np.int32), l=l.astype(np.int8), cap=cap)
    rep["seconds"] = round(time.time() - t0, 1)
    print(json.dumps(rep, indent=1))
    if a.json: json.dump(rep, open(a.json, "w"), indent=1)
    return 0 if rep["assemblable"] else 1


if __name__ == "__main__":
    sys.exit(main())

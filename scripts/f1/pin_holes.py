#!/usr/bin/env python3
"""Filament-pin connectors for a glued joint between two parts (owner 2026-12-14: "Ok add but should fit perfectly").

A 1.75 mm PLA filament piece is the pin. ONE hole solid H per pin (a 64-gon cylinder, --hole-d 2.0 by default: FDM
holes print ~0.1 mm undersize, so 2.0 gives a snug slide fit for 1.75 filament) crosses the glue joint and is
subtracted from BOTH parts (manifold3d, exact), so the two holes are coaxial by construction; the check re-fits each
part's hole axis from its own wall vertices and reports the offset.

  axis      the assembly direction: the area-weighted mean normal of A's joint caps (A's caps within 0.3 mm of B's
            caps), i.e. the direction in which B comes off A; --axis x,y,z overrides; --axis search tries a sphere of
            directions (exact overlap of A and B moved 2 mm) and takes the freest. ALWAYS reported: the exact overlap
            after sliding B off by 0.5 / 2 mm along the axis. > 0.5 mm3 = the joint cannot be assembled along it
            (undercuts: e.g. a strand half-buried in a channel), the result is FAIL whatever the pins.
  depth     --depth 5 mm into each part (pin = 2 x depth), chamfer --chamfer 0.3 mm at the mouth on both sides.
  wall      every point of the hole surface (wall + bottoms) is >= --wall 1.2 mm inside the ASSEMBLED solid A u B
            (exact point-to-triangle distance to the union's surface), so no hole breaks through a visible surface;
            then an exact boolean: (H dilated by the wall) minus (A u B) must have zero volume.
  placement candidates = A's joint-cap face centroids (0.75 mm grid); feasible = wall rule; N pins chosen by
            farthest-point spread (spread pins stop rotation). If no candidate is feasible the joint is reported as
            too small and nothing is changed.
  colour    the parts' faces keep their labels (face_id carried); hole walls take the label of the nearest joint-cap
            face. New key `hole` marks them (NOT `cap`: glue_fit's cap-gap test must not see them).

usage:
  pin_holes.py A.npz B.npz OUT_A.npz OUT_B.npz [--n 3] [--hole-d 2.0] [--depth 5] [--wall 1.2] [--chamfer 0.3]
               [--axis x,y,z|search] [--names saint,serpent] [--json out.json]
  pin_holes.py --coupon OUT.stl [--variants 1.9,2.0,2.1] [--depth 5]   fit-test coupon: two 30x10x6 mm strips, three
               10x10x6 blocks each with a blind hole of each size, 1/2/3 notches on the front edge = 1st/2nd/3rd size.
npz keys: v, f, l, cap (bool per face); outputs add `hole`. Both parts in the SAME (assembled) frame."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import manifold3d as m3
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import meshops  # noqa: E402

SEG = 64


def mk(v, f, fid=None):
    v = np.array(np.asarray(v)[:, :3], np.float32, order="C", copy=True); f = np.array(f, np.uint32, order="C", copy=True)
    if fid is None:
        return m3.Manifold(m3.Mesh(vert_properties=v, tri_verts=f))
    return m3.Manifold(m3.Mesh(vert_properties=v, tri_verts=f, face_id=np.ascontiguousarray(fid, np.uint32)))


def to_np(M):
    o = M.to_mesh(); v = np.asarray(o.vert_properties)[:, :3].astype(float); f = np.asarray(o.tri_verts).astype(np.int64)
    fid = np.asarray(o.face_id).astype(np.int64)
    ri = np.asarray(o.run_index).astype(np.int64); ro = np.asarray(o.run_original_id).astype(np.int64)
    orig = np.repeat(ro, np.diff(ri) // 3)
    return v, f, fid, orig


def frame(d):
    d = d / np.linalg.norm(d); a = np.array([1.0, 0, 0]) if abs(d[0]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(d, a); u /= np.linalg.norm(u); w = np.cross(d, u)
    return u, w, d


def place(M, d, p):
    """manifold built along +z, centred at 0 -> axis d through p."""
    u, w, d = frame(d); R = np.c_[u, w, d]            # columns: local x, y, z in world
    T = np.c_[R, p].astype(float)
    return M.transform(T.tolist())


def slide_search(MA, MB, move=2.0, step=15, hint=None, refine=True, prefer=None, free=0.5):
    """Assembly (separability) test: exact overlap volume of A and B moved `move` mm along d, over a sphere of
    directions (step deg), then a local refine round the best. A joint that can be assembled has a direction with ~0
    overlap. Returns (best_d, best_overlap_mm3, top5 list)."""
    dirs = []
    for el in range(-90 + step, 90, step):
        for az in range(0, 360, step):
            e, a_ = np.radians(el), np.radians(az); dirs.append([np.cos(e) * np.sin(a_), np.cos(e) * np.cos(a_), np.sin(e)])
    dirs += [[0, 0, 1.0], [0, 0, -1.0]] + ([list(hint)] if hint is not None else [])
    ev = lambda d: abs((MA ^ MB.translate((move * np.asarray(d) / np.linalg.norm(d)).tolist())).volume())
    res = sorted([(ev(d), tuple(np.round(np.asarray(d) / np.linalg.norm(d), 4))) for d in dirs])
    if refine:
        b = np.array(res[0][1]); u, w, _ = frame(b)
        for sc in (np.radians(step) / 2, np.radians(step) / 6):
            for i in range(-2, 3):
                for j in range(-2, 3):
                    d = b + np.tan(sc * i / 2) * u + np.tan(sc * j / 2) * w; d = d / np.linalg.norm(d)
                    res.append((ev(d), tuple(np.round(d, 4))))
            res.sort(); b = np.array(res[0][1]); u, w, _ = frame(b)
    if prefer is not None:      # several free directions (a flat joint slides along itself too): take the free one
        pv = np.asarray(prefer) / np.linalg.norm(prefer)          # closest to `prefer` (pins: the joint normal)
        fr = [x for x in res if x[0] <= free]
        if fr:
            best = max(fr, key=lambda x: float(np.dot(x[1], pv))); res.remove(best); res.insert(0, best)
    return np.array(res[0][1]), res[0][0], [(round(v, 3), list(d)) for v, d in res[:5]]


def hole_solid(r, depth, chamfer):
    H = m3.Manifold.cylinder(2 * depth, r, r, SEG, True)
    if chamfer > 0:
        c1 = m3.Manifold.cylinder(chamfer, r + chamfer, r, SEG, False)                     # z 0..ch, wide at 0
        c2 = m3.Manifold.cylinder(chamfer, r, r + chamfer, SEG, False).translate([0, 0, -chamfer])
        H = H + c1 + c2
    return H


def tri_closest(p, a, b, c):
    """exact closest point on triangles (a, b, c) to points p (all (n,3)), Ericson 5.1.5, vectorised."""
    ab, ac, ap_ = b - a, c - a, p - a
    d1 = np.einsum("ij,ij->i", ab, ap_); d2 = np.einsum("ij,ij->i", ac, ap_)
    bp = p - b; d3 = np.einsum("ij,ij->i", ab, bp); d4 = np.einsum("ij,ij->i", ac, bp)
    cp = p - c; d5 = np.einsum("ij,ij->i", ab, cp); d6 = np.einsum("ij,ij->i", ac, cp)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    den = np.where(np.abs(va + vb + vc) < 1e-30, 1e-30, va + vb + vc)
    v = vb / den; w = vc / den
    out = a + ab * v[:, None] + ac * w[:, None]
    m = (d1 <= 0) & (d2 <= 0); out[m] = a[m]
    m = (d3 >= 0) & (d4 <= d3); out[m] = b[m]
    m = (vc <= 0) & (d1 >= 0) & (d3 <= 0); t = d1 / np.where(d1 - d3 == 0, 1e-30, d1 - d3); out[m] = (a + ab * t[:, None])[m]
    m = (d6 >= 0) & (d5 <= d6); out[m] = c[m]
    m = (vb <= 0) & (d2 >= 0) & (d6 <= 0); t = d2 / np.where(d2 - d6 == 0, 1e-30, d2 - d6); out[m] = (a + ac * t[:, None])[m]
    e = (d4 - d3) + (d5 - d6)
    m = (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0); t = (d4 - d3) / np.where(e == 0, 1e-30, e)
    out[m] = (b + (c - b) * t[:, None])[m]
    return out


class Surf:
    """signed distance to a closed mesh: exact distance to the k nearest-centroid triangles; sign by the normal of the
    closest triangle (robust away from the surface, which is all the wall test needs)."""
    def __init__(self, V, F):
        self.V, self.F = V, F; self.c = V[F].mean(1); self.n = meshops.face_normals_areas(V, F)[0]
        self.T = cKDTree(self.c)

    def sd(self, P, k=12):
        _, I = self.T.query(P, k=k, workers=-1)
        best = np.full(len(P), np.inf); sgn = np.ones(len(P))
        for j in range(k):
            f = self.F[I[:, j]]; q = tri_closest(P, self.V[f[:, 0]], self.V[f[:, 1]], self.V[f[:, 2]])
            dd = np.linalg.norm(P - q, axis=1); upd = dd < best; best[upd] = dd[upd]
            s = np.einsum("ij,ij->i", P - q, self.n[I[:, j]]); sgn[upd] = np.where(s > 0, 1.0, -1.0)[upd]
        return sgn * best                                   # < 0 inside


def hole_samples(r, depth, n_ang=24, n_ax=21):
    t = np.linspace(0, 2 * np.pi, n_ang, endpoint=False); z = np.linspace(-depth, depth, n_ax)
    wall = np.c_[np.repeat(np.cos(t)[None], n_ax, 0).ravel() * r, np.repeat(np.sin(t)[None], n_ax, 0).ravel() * r, np.repeat(z, n_ang)]
    disc = []
    for zz in (-depth, depth):
        for rr in (0.0, r * 0.5, r):
            k = 1 if rr == 0 else 12; tt = np.linspace(0, 2 * np.pi, k, endpoint=False)
            disc.append(np.c_[np.cos(tt) * rr, np.sin(tt) * rr, np.full(k, zz)])
    return np.vstack([wall] + disc)


def bodies(F, nv):
    fa, fb, _ = meshops.face_adjacency(F, nv)
    nb = connected_components(coo_matrix((np.ones(len(fa)), (fa, fb)), shape=(len(F), len(F))), directed=False)[0]
    E = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, cnt = np.unique(E, axis=0, return_counts=True)
    return int(nb), int((cnt == 1).sum()), int((cnt > 2).sum())


def coupon(out, sizes, depth, ch):
    blocks = []
    for strip in range(2):
        y0 = strip * 14.0
        for i, dd in enumerate(sizes):
            B = m3.Manifold.cube([10, 10, 6]).translate([i * 10.0, y0, 0])
            H = hole_solid(dd / 2, depth, ch).translate([i * 10.0 + 5, y0 + 5, 6.0])     # blind, depth from the top
            B = B - H
            for k in range(i + 1):                                                        # notches on the front edge
                B = B - m3.Manifold.cube([0.8, 1.6, 7]).translate([i * 10.0 + 1.2 + k * 1.6, y0 - 0.8, -0.5])
            blocks.append(B)
    M = blocks[0]
    for b in blocks[1:]:
        M = M + b
    v, f, _, _ = to_np(M)
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    with open(out, "wb") as fh:
        fh.write(b"pin fit test coupon".ljust(80, b" ")); fh.write(np.uint32(len(f)).tobytes())
        rec = np.zeros(len(f), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
        rec["n"] = n; rec["v"] = v[f]; fh.write(rec.tobytes())
    rep = {"coupon": out, "faces": int(len(f)), "volume_mm3": round(M.volume(), 1), "bbox_mm": np.ptp(v, 0).round(2).tolist(),
           "holes_mm": sizes, "notches": "1/2/3 notches on the front edge = 1st/2nd/3rd hole size", "depth_mm": depth,
           "chamfer_mm": ch, "bodies_open_nonmanifold": bodies(f, len(v))}
    print(json.dumps(rep, indent=1))
    return rep


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*"); ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--hole-d", type=float, default=2.0); ap.add_argument("--depth", type=float, default=5.0)
    ap.add_argument("--wall", type=float, default=1.2); ap.add_argument("--chamfer", type=float, default=0.3)
    ap.add_argument("--axis"); ap.add_argument("--names", default="A,B"); ap.add_argument("--json")
    ap.add_argument("--grid", type=float, default=0.75); ap.add_argument("--coupon")
    ap.add_argument("--variants", default="1.9,2.0,2.1")
    a = ap.parse_args()
    if a.coupon:
        rep = coupon(a.coupon, [float(x) for x in a.variants.split(",")], a.depth, a.chamfer)
        if a.json: json.dump(rep, open(a.json, "w"), indent=1)
        return 0
    if len(a.files) != 4: ap.error("give A.npz B.npz OUT_A.npz OUT_B.npz")
    na_, nb_ = a.names.split(",")
    A = np.load(a.files[0]); B = np.load(a.files[1])
    VA, FA, LA, CA = A["v"].astype(float), A["f"].astype(np.int64), A["l"].astype(np.int64), A["cap"].astype(bool)
    VB, FB, LB, CB = B["v"].astype(float), B["f"].astype(np.int64), B["l"].astype(np.int64), B["cap"].astype(bool)
    r = a.hole_d / 2
    rep = {"A": a.files[0], "B": a.files[1], "names": [na_, nb_], "hole_d_mm": a.hole_d, "depth_each_mm": a.depth,
           "wall_mm": a.wall, "chamfer_mm": a.chamfer, "segments": SEG}
    # joint caps
    nA, arA = meshops.face_normals_areas(VA, FA); cA = VA[FA].mean(1); cB = VB[FB].mean(1)
    # A's caps that lie on B's caps (exact point-to-triangle distance: the two caps need not share triangles)
    dj = np.abs(Surf(VB, FB[CB]).sd(cA[CA], k=8)) if CB.any() and CA.any() else np.zeros(0)
    jA = np.zeros(len(FA), bool); jA[np.flatnonzero(CA)[dj < 0.05]] = True
    rep["joint_area_mm2"] = round(float(arA[jA].sum()), 1)
    if not jA.any():
        rep["result"] = "NO JOINT (A has no cap faces on B)"; print(json.dumps(rep, indent=1))
        if a.json: json.dump(rep, open(a.json, "w"), indent=1)
        return 2
    MA = mk(VA, FA, np.arange(len(FA))); MB = mk(VB, FB, np.arange(len(FB)))
    if a.axis and a.axis != "search":
        d = np.array([float(x) for x in a.axis.split(",")])
    else:
        d = (nA[jA] * arA[jA, None]).sum(0)
    d = d / np.linalg.norm(d)
    if a.axis == "search":
        rep["axis_from_cap_normals"] = d.round(4).tolist()
        d, ov, top = slide_search(MA, MB, hint=d, prefer=d); rep["axis_search_top5_overlap_mm3_at_2mm"] = top
    rep["axis_B_off_A"] = d.round(4).tolist(); rep["assembly_direction_B_onto_A"] = (-d).round(4).tolist()
    cosj = nA[jA] @ d
    rep["joint_area_facing_against_axis_pct"] = round(100 * float(arA[jA][cosj < 0].sum() / arA[jA].sum()), 2)
    rep["joint_normal_angle_to_axis_deg_p50_p95"] = [round(float(np.degrees(np.arccos(np.clip(np.percentile(cosj, q), -1, 1)))), 1) for q in (50, 5)]
    # separability along the axis: B moved off A by 0.5 and 2 mm must not touch A (exact boolean)
    rep["slide_overlap_mm3"] = {f"{m}mm": round(abs((MA ^ MB.translate((m * d).tolist())).volume()), 3) for m in (0.5, 2.0)}
    rep["separable_along_axis"] = bool(max(rep["slide_overlap_mm3"].values()) <= 0.5)
    # union and candidates
    # the union for the wall test: B nudged 0.02 mm onto A as well, so an exactly coincident joint (a part cut by
    # the other, e.g. assembly_split --fill-back) cannot leave a zero-volume internal sheet that every hole crosses
    U = MA + MB + MB.translate((-0.02 * d).tolist()); vu, fu, _, _ = to_np(U); S = Surf(vu, fu)
    cand = cA[jA]; cn = nA[jA]; key = np.floor(cand / a.grid).astype(np.int64)
    _, first = np.unique(key, axis=0, return_index=True); cand = cand[first]; cn = cn[first]
    u, w, dd = frame(d); Rm = np.c_[u, w, dd]
    # 1) the joint must cross the axis cleanly here (local joint normal within ~53 deg of the axis)
    al = cn @ d >= 0.6
    # 2) along the axis: the A side [-depth, -0.3] inside A, the B side [0.3, depth] inside B (>= 90 % of samples)
    SA, SB = Surf(VA, FA), Surf(VB, FB)
    tl = np.linspace(0.3, a.depth, 12)
    PA = (cand[:, None, :] - tl[None, :, None] * d).reshape(-1, 3); PB = (cand[:, None, :] + tl[None, :, None] * d).reshape(-1, 3)
    inA = (SA.sd(PA, k=8) < 0).reshape(len(cand), -1).mean(1); inB = (SB.sd(PB, k=8) < 0).reshape(len(cand), -1).mean(1)
    sides = (inA >= 0.9) & (inB >= 0.9)
    rep["candidates_aligned_and_two_sided"] = int((al & sides).sum())
    loc = hole_samples(r, a.depth)
    mw = np.full(len(cand), -9.0)
    idx = np.flatnonzero(al & sides)
    for i0 in range(0, len(idx), 400):
        ii = idx[i0:i0 + 400]; cc = cand[ii]; P = (cc[:, None, :] + (loc @ Rm.T)[None]).reshape(-1, 3)
        s_ = S.sd(P, k=8).reshape(len(cc), -1)
        mw[ii] = (-s_).min(1)
    ok = mw >= a.wall + 0.05
    rep["candidates"] = int(len(cand)); rep["feasible"] = int(ok.sum())
    if not ok.any():
        rep["result"] = f"SKIPPED: no point on the joint holds a {a.hole_d} mm hole with a {a.wall} mm wall (best wall {mw.max():.2f} mm)"
        # diagnostics: where the best candidate's hole comes closest to (or leaves) the union's surface
        if len(idx):
            ib = int(np.argmax(mw)); P = cand[ib] + loc @ Rm.T; s_ = S.sd(P, k=8); jw = int(np.argmax(s_))
            top = np.argsort(-mw[idx])[:20]
            rep["diag"] = {"best_candidate_xyz": np.round(cand[ib], 2).tolist(), "worst_sample_local_uvw": np.round(loc[jw], 2).tolist(),
                           "worst_sample_xyz": np.round(P[jw], 2).tolist(), "worst_sd": round(float(s_[jw]), 3),
                           "best20_xyz_wall": [[*np.round(cand[idx[t_]], 1).tolist(), round(float(mw[idx[t_]]), 2)] for t_ in top],
                           "wall_hist_mm": np.histogram(mw[idx], bins=[-9, -3, -2, -1, -0.5, 0, 0.5, 1, 1.25, 9])[0].tolist()}
        print(json.dumps(rep, indent=1))
        if a.json: json.dump(rep, open(a.json, "w"), indent=1)
        return 2
    fe = cand[ok]; fw = mw[ok]
    # farthest-point spread (start: the feasible point farthest from the feasible centroid)
    pick = [int(np.argmax(np.linalg.norm(fe - fe.mean(0), axis=1)))]
    dmin = np.linalg.norm(fe - fe[pick[0]], axis=1)
    while len(pick) < min(a.n, len(fe)):
        j = int(np.argmax(dmin)); pick.append(j); dmin = np.minimum(dmin, np.linalg.norm(fe - fe[j], axis=1))
    pins = fe[pick]
    # holes
    H = None
    for p in pins:
        h = place(hole_solid(r, a.depth, a.chamfer), d, p)
        H = h if H is None else H + h
    HID = H.original_id() if hasattr(H, "original_id") else None
    A2 = MA - H; B2 = MB - H
    out = {}
    for tag, M2, L0, C0, MO in (("A", A2, LA, CA, MA), ("B", B2, LB, CB, MB)):
        v, f, fid, orig = to_np(M2)
        mid = int(np.asarray(MO.to_mesh().run_original_id)[0])
        isorig = orig == mid
        lab = np.where(isorig, L0[np.clip(fid, 0, len(L0) - 1)], -1); cap = np.where(isorig, C0[np.clip(fid, 0, len(C0) - 1)], False)
        hole = ~isorig
        c2 = v[f].mean(1)
        jc = cA[jA] if tag == "A" else cB[CB]; jl = LA[jA] if tag == "A" else LB[CB]
        lab[hole] = jl[cKDTree(jc).query(c2[hole])[1]]
        nb, oe, nm = bodies(f, len(v))
        out[tag] = dict(v=v, f=f, l=lab, cap=cap, hole=hole)
        rep[f"{tag}_check"] = {"faces": int(len(f)), "bodies": nb, "open_edges": oe, "nonmanifold_edges": nm,
                               "status": str(M2.status()), "volume_mm3": round(M2.volume(), 1),
                               "removed_mm3": round(MO.volume() - M2.volume(), 2),
                               "visible_faces_relabelled": int((isorig & (lab != L0[np.clip(fid, 0, len(L0) - 1)])).sum())}
    # per pin: coaxiality from each part's own hole wall, depth in each part, exact wall, exact dilated-hole boolean
    rep["pins"] = []
    for p in pins:
        r_ = {"at": p.round(3).tolist()}
        axes = {}
        for tag in ("A", "B"):
            o = out[tag]; hf = o["f"][o["hole"]]
            if not len(hf):
                r_[f"{tag}_hole"] = "missing"; continue
            nrm = meshops.face_normals_areas(o["v"], hf)[0]
            cyl = np.abs(nrm @ d) < 0.02                       # the hole's cylindrical wall (not bottom, not chamfer)
            pv = o["v"][np.unique(hf[cyl])]
            q = pv - p; t = q @ d
            near = (np.linalg.norm(q - t[:, None] * d, axis=1) < r + 0.5) & (np.abs(t) <= a.depth + 0.01)
            pv, t = pv[near], t[near]
            if len(pv) < 6:
                r_[f"{tag}_hole"] = "missing"; continue
            # Kasa circle fit in the plane normal to the axis (a partial arc is enough on an oblique joint)
            X = np.c_[(pv - p) @ u, (pv - p) @ w]
            M_ = np.c_[2 * X, np.ones(len(X))]; sol = np.linalg.lstsq(M_, (X ** 2).sum(1), rcond=None)[0]
            ctr = sol[:2]; rad = float(np.sqrt(sol[2] + ctr @ ctr))
            axes[tag] = ctr
            r_[f"{tag}_fit_radius_mm"] = round(rad, 4)
            r_[f"{tag}_hole_length_mm"] = round(float(t.max() - t.min()), 3)     # mouth (joint) to bottom, along the axis
        if "A" in axes and "B" in axes:
            r_["axis_offset_A_vs_B_mm"] = round(float(np.linalg.norm(axes["A"] - axes["B"])), 4)
        Pw = p + hole_samples(r, a.depth, 48, 41) @ Rm.T
        r_["min_wall_mm"] = round(float(np.abs(S.sd(Pw, k=16)).min()), 3)    # inside-ness: the exact boolean below
        tl = np.linspace(0.3, a.depth, 24)
        r_["A_side_in_A_pct"] = round(100 * float((SA.sd(p - tl[:, None] * d, k=12) < 0).mean()), 1)
        r_["B_side_in_B_pct"] = round(100 * float((SB.sd(p + tl[:, None] * d, k=12) < 0).mean()), 1)
        r_["joint_normal_dot_axis"] = round(float(nA[jA][cKDTree(cA[jA]).query(p)[1]] @ d), 3)
        # exact dilation of the hole by the wall (Minkowski sum with a ball; a flat-ended fat cylinder would also
        # demand material diagonally past the hole's bottom edge, which the rule does not ask)
        Hd = place(m3.Manifold.cylinder(2 * a.depth, r, r, 32, True).minkowski_sum(m3.Manifold.sphere(a.wall, 24)), d, p)
        r_["dilated_hole_outside_union_mm3"] = round(abs((Hd - U).volume()), 4)
        r_["result"] = "PASS" if (r_.get("axis_offset_A_vs_B_mm", 9) < 0.05 and r_["min_wall_mm"] >= a.wall - 0.01
                                  and r_["dilated_hole_outside_union_mm3"] < 1e-3) else "FAIL"
        rep["pins"].append(r_)
    if len(pins) > 1:
        D = np.linalg.norm(pins[:, None] - pins[None], axis=2); rep["pin_spacing_min_max_mm"] = [round(float(D[D > 0].min()), 2), round(float(D.max()), 2)]
    rep["result"] = "PASS" if rep["separable_along_axis"] and all(x["result"] == "PASS" for x in rep["pins"]) and all(
        rep[f"{t}_check"]["bodies"] == 1 and rep[f"{t}_check"]["open_edges"] == 0 for t in ("A", "B")) else "FAIL"
    for tag, path in (("A", a.files[2]), ("B", a.files[3])):
        o = out[tag]; np.savez(path, v=o["v"], f=o["f"].astype(np.int32), l=o["l"].astype(np.int8), cap=o["cap"], hole=o["hole"])
    print(json.dumps(rep, indent=1))
    if a.json: json.dump(rep, open(a.json, "w"), indent=1)
    return 0 if rep["result"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

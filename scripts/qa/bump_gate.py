"""bump_gate.py: two body checks the owner had to fix by hand in Orca on the saree bride (2026-12-15, FACE3-STRONGEAR-READY):

  bump   BUMP = ONE COLOUR.  Every sculpted convex bump (bead, stud ball, fingernail, button) found from the CLAY must carry
         one label.  The clay is split into crease-bounded parts (scripts/qa/clay_parts.py); a part is a BUMP when it is
         small (--bump-min..--bump-max mm2) and sticks out of its rim (protrusion >= --protrude x sqrt(area)).  The
         minority area of each bump (everything that is not its majority label) is the finding: pale crescents on the
         undersides of gold beads, a half-skin stud ball, ragged nail paint.
  edge   SAWTOOTH.  For every label pair (and the hairline = skin against the largest hair body, and each pair INSIDE
         bumps) each boundary edge gets the TORTUOSITY of the boundary within --edge-r mm: boundary length / extent.
         Smooth ~1.0-1.15, triangle-step sawtooth ~1.3-1.5.  A pair FAILS when >= --edge-share of its length is above
         --edge-max.  Saree bride face3e (r 0.4): designed eye edge skin|white 0.19 rough, hairline 0.36, gold|red 0.42
         (thin margin; the mesh edges are 0.12 mm, so a 0.4 mm ball holds ~7 edges).

usage: python scripts/qa/bump_gate.py MESH.npz --palette "skin=#..,black=#..,..." [--out F.json] [--parts PARTS.npz]
          [--bump-min 0.3 --bump-max 40 --protrude 0.12 --minor-min 0.04 --minor-share 0.03]
          [--edge-r 0.35 --edge-max 0.025 --edge-share 0.10] [--pairs skin:black,gold:red]
--parts caches the clay split (clay_parts takes ~1-3 min on 2 M faces).  Exit 1 when anything is printable (FAIL).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "qa"))


def bumps(P, part, L, nl, bump_min=0.3, bump_max=40.0, protrude=0.12):
    """-> table per part (area, majority, minority area per label, protrusion, is_bump)."""
    E = P.edges(); fa, fb = E["fa"], E["fb"]
    npart = int(part.max()) + 1
    area = np.bincount(part, P.area, npart)
    H = np.bincount(part * nl + L, P.area, npart * nl).reshape(npart, nl)
    maj = H.argmax(1)
    # rim faces = faces on the part border; protrusion = how far the part's area-weighted centre stands out of the rim
    # centre along the part's mean normal (a bead / stud / nail stands out, a flat patch or a groove does not)
    rim = np.zeros(len(P.F), bool); d = part[fa] != part[fb]; rim[fa[d]] = True; rim[fb[d]] = True
    w = P.area
    cs = np.stack([np.bincount(part, w * P.cent[:, k], npart) for k in range(3)], 1) / np.maximum(area, 1e-12)[:, None]
    ns = np.stack([np.bincount(part, w * P.normal[:, k], npart) for k in range(3)], 1)
    nn = np.linalg.norm(ns, axis=1); ns = ns / np.maximum(nn, 1e-12)[:, None]
    ra = np.bincount(part, w * rim, npart)
    rc = np.stack([np.bincount(part, w * rim * P.cent[:, k], npart) for k in range(3)], 1) / np.maximum(ra, 1e-12)[:, None]
    h = ((cs - rc) * ns).sum(1)
    # a closed-ish bump (bead) has a small net normal: use the sphere-like test too (net normal / area small)
    flat = nn / np.maximum(area, 1e-12)
    is_b = (area >= bump_min) & (area <= bump_max) & (ra > 0) & ((h >= protrude * np.sqrt(area)) | (flat < 0.55))
    return dict(area=area, H=H, maj=maj, h=h, flat=flat, is_bump=is_b, cent=cs)


def edge_roughness(P, L, a, b, r=0.25, kmax=40, sel=None):
    """label-pair a|b boundary -> (edge midpoints, TORTUOSITY, edge length).  Tortuosity at an edge = boundary length
    inside a ball of radius r / the boundary's extent there (sqrt(12 x largest PCA variance)): a smooth curve ~1.0-1.15
    (designed eye edge 1.14 on the saree bride), a triangle-step sawtooth ~1.3-1.5.  A line fit was tried first: it
    calls every bead outline rough (curvature), tortuosity does not.  `sel` (bool per edge) restricts the edges."""
    E = P.edges(); e, fa, fb = E["e"], E["fa"], E["fb"]
    m = ((L[fa] == a) & (L[fb] == b)) | ((L[fa] == b) & (L[fb] == a))
    if sel is not None:
        m &= sel
    if m.sum() < 8:
        return None
    ee = e[m]; X = P.V[ee].mean(1); ln = np.linalg.norm(P.V[ee[:, 0]] - P.V[ee[:, 1]], axis=1)
    T = cKDTree(X)
    k = min(kmax, len(X))
    dd, ii = T.query(X, k=k, distance_upper_bound=r)
    ok = np.isfinite(dd); ii = np.where(ok, ii, 0); wgt = ok.astype(float); cnt = wgt.sum(1)
    Y = X[ii]
    mu = (Y * wgt[..., None]).sum(1) / np.maximum(cnt, 1)[:, None]
    D = (Y - mu[:, None, :]) * wgt[..., None]
    C = np.einsum("nki,nkj->nij", D, D) / np.maximum(cnt, 1)[:, None, None]
    ext = np.sqrt(12.0 * np.clip(np.linalg.eigvalsh(C)[:, -1], 0, None))
    loc = (ln[ii] * wgt).sum(1)
    tau = loc / np.maximum(ext, 1e-6)
    tau[(cnt < 4) | (ext < 0.5 * r)] = np.nan                # ends of short pieces: no measure
    return X, tau, ln


def nms(points, score, radius=1.0, top=12):
    o = np.argsort(-score); keep = []
    for i in o:
        if not np.isfinite(score[i]):
            continue
        if all(np.linalg.norm(points[i] - points[j]) > radius for j in keep):
            keep.append(i)
        if len(keep) >= top:
            break
    return keep


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mesh"); ap.add_argument("--palette", required=True); ap.add_argument("--out"); ap.add_argument("--parts")
    ap.add_argument("--crease-deg", type=float, default=25.0); ap.add_argument("--close-mm", type=float, default=0.10)
    ap.add_argument("--min-part", type=float, default=0.15)
    ap.add_argument("--bump-min", type=float, default=0.3); ap.add_argument("--bump-max", type=float, default=40.0)
    ap.add_argument("--protrude", type=float, default=0.12)
    ap.add_argument("--minor-min", type=float, default=0.04, help="printable minority area per bump (mm2)")
    ap.add_argument("--minor-share", type=float, default=0.03)
    ap.add_argument("--edge-r", type=float, default=0.4); ap.add_argument("--edge-max", type=float, default=1.25,
                    help="tortuosity above which an edge piece is rough")
    ap.add_argument("--edge-share", type=float, default=0.35, help="FAIL a pair when this share of its length is rough")
    ap.add_argument("--hair", default="black", help="hair label: the 'hairline' row = skin against the largest hair body")
    ap.add_argument("--fix", help="write a fixed npz: in every bump whose majority is in --fix-majority, faces of the "
                    "labels in --fix-from take the majority (the clay part is the protection: nothing outside it changes)")
    ap.add_argument("--fix-majority", default="gold"); ap.add_argument("--fix-from", default="skin")
    ap.add_argument("--fix-beads", type=float, default=0.0, help="also turn a whole SMALL bump (<= this mm2) to the "
                    "--fix-majority label when it already carries >= --bead-share of it and >= 20 %% of its border touches "
                    "parts of that label (a bead painted mostly skin among gold beads); 0 = off")
    ap.add_argument("--bead-share", type=float, default=0.25)
    ap.add_argument("--fix-min-share", type=float, default=0.0, help="fix only bumps whose majority label already covers "
                    ">= this share (krishna r1d: a 35 mm2 clay part = beads + flute + skin, 32 %% gold, went all gold; 0.6 "
                    "keeps real two-colour beads and skips such merged parts); 0 = off")
    ap.add_argument("--fix-vote", action="store_true", help="STRAND VOTE (krishna r1d 2026-12-15: a green bead in a "
                    "green strand was half gold, gold won the majority and the strand lost a bead): a two-colour bump whose "
                    "majority is in --fix-majority takes the label its NEIGHBOUR bumps carry (shared border length, clean "
                    "neighbours only) when that label is in --fix-majority and already covers >= --bead-share of it; "
                    "list e.g. --fix-majority gold,green so both bead colours are fixed")
    ap.add_argument("--pairs", default="", help="label pairs to score, e.g. skin:black,gold:red (default: all present)")
    a = ap.parse_args(argv)
    import clay_parts as CP
    from qa_az.core import Palette
    t0 = time.time()
    pl = Palette.parse(a.palette); names = list(pl.names); nl = len(names)
    P = CP.load_part(a.mesh); L = P.L.astype(np.int64)
    if a.parts and Path(a.parts).exists() and len(np.load(a.parts)["part"]) == len(L):
        part = np.load(a.parts)["part"]
    else:
        part, _, _ = CP.clay_parts(P, a.crease_deg, a.close_mm, a.min_part)
        if a.parts:
            np.savez_compressed(a.parts, part=part)
    B = bumps(P, part, L, nl, a.bump_min, a.bump_max, a.protrude)
    findings = []
    ids = np.flatnonzero(B["is_bump"])
    for p in ids:
        h = B["H"][p]; mj = int(B["maj"][p]); minor = float(h.sum() - h[mj])
        if minor < 0.01:
            continue
        share = minor / max(float(h.sum()), 1e-9)
        by = {names[k]: round(float(h[k]), 3) for k in range(nl) if k != mj and h[k] >= 0.005}
        findings.append(dict(type="bump_two_colour", at=[round(float(x), 3) for x in B["cent"][p]], part=int(p),
                             area_mm2=round(float(B["area"][p]), 3), majority=names[mj], minority_mm2=round(minor, 3),
                             minority_share=round(share, 3), minority_by=by,
                             printable=bool(minor >= a.minor_min and share >= a.minor_share), spread_mm=round(float(np.sqrt(B["area"][p])), 2)))
    nb = len(ids)
    by_maj = {}
    for f in findings:
        d = by_maj.setdefault(f["majority"], dict(bumps_with_minority=0, printable=0, minority_mm2=0.0))
        d["bumps_with_minority"] += 1; d["printable"] += int(f["printable"]); d["minority_mm2"] = round(d["minority_mm2"] + f["minority_mm2"], 3)
    bump_sum = dict(parts=int(part.max()) + 1, bumps=int(nb), bumps_by_majority={names[k]: int((B["maj"][ids] == k).sum()) for k in range(nl)},
                    with_minority=by_maj)
    print(f"  bumps: {nb} of {bump_sum['parts']} clay parts; {bump_sum['bumps_by_majority']}")
    for k, v in by_maj.items():
        print(f"    majority {k}: {v}")
    # edges
    present = set(np.unique(L).tolist())
    if a.pairs:
        pairs = [tuple(names.index(x) for x in s.split(":")) for s in a.pairs.split(",") if s]
    else:
        pairs = [(i, j) for i in range(nl) for j in range(i + 1, nl) if i in present and j in present]
    edges = {}
    jobs = [(i, j, f"{names[i]}|{names[j]}", None) for (i, j) in pairs]
    if "skin" in names and a.hair in names:
        from qa_az.core import components
        Ee = P.edges(); fa_, fb_ = Ee["fa"], Ee["fb"]; hb = names.index(a.hair)
        hm = L == hb; kk = hm[fa_] & hm[fb_]
        _, comp = components(len(L), fa_[kk], fb_[kk])
        ar = np.bincount(comp[hm], P.area[hm]); big = int(ar.argmax())
        body = hm & (comp == big)
        jobs.append((names.index("skin"), hb, "hairline (skin|hair body)", body[fa_] | body[fb_]))
    # the same pairs INSIDE bumps (nail paint on a finger, stud, bead edges): ragged paint on a bump
    Eb = P.edges(); inb_ = np.isin(part, np.flatnonzero(B["is_bump"]))
    selb = inb_[Eb["fa"]] & inb_[Eb["fb"]]
    jobs += [(i, j, f"{names[i]}|{names[j]} inside bumps", selb) for (i, j) in pairs]
    for (i, j, key, sel) in jobs:
        r = edge_roughness(P, L, i, j, a.edge_r, sel=sel)
        if r is None:
            continue
        X, tau, vl = r
        good = np.isfinite(tau)
        tot = float(vl.sum()); rough_len = float(vl[good & (tau > a.edge_max)].sum())
        sh = rough_len / max(float(vl[good].sum()), 1e-9)
        edges[key] = dict(length_mm=round(tot, 1), tau_p50=round(float(np.nanpercentile(tau, 50)), 3),
                          tau_p90=round(float(np.nanpercentile(tau, 90)), 3), rough_share=round(sh, 3),
                          rough_mm=round(rough_len, 1), printable=bool(sh >= a.edge_share and rough_len >= 2.0))
        # worst spots: mean tortuosity over 0.5 mm (one bad triangle is not a sawtooth)
        sm = np.array([np.nanmean(tau[q]) if len(q) else np.nan for q in cKDTree(X).query_ball_point(X, 0.5)]) if len(X) < 60000 else tau
        sc = np.where(np.isfinite(sm), sm, -1)
        for q in nms(X, sc, 1.5, 8):
            if sm[q] > a.edge_max:
                findings.append(dict(type="edge_sawtooth", pair=key, at=[round(float(x), 3) for x in X[q]],
                                     tau=round(float(sm[q]), 3), spread_mm=0.75, area_mm2=0.0, printable=edges[key]["printable"]))
        print(f"  edge {key}: {edges[key]}")
    if a.fix:
        fm = [names.index(x) for x in a.fix_majority.split(",") if x in names]
        ff = [names.index(x) for x in a.fix_from.split(",") if x in names]
        msh = B["H"].max(1) / np.maximum(B["area"], 1e-12)
        tgt = np.flatnonzero(B["is_bump"] & np.isin(B["maj"], fm) & (msh >= a.fix_min_share))
        print(f"  fix: {int((B['is_bump'] & np.isin(B['maj'], fm) & (msh < a.fix_min_share)).sum())} bumps skipped "
              f"(majority share < {a.fix_min_share})")
        inb = np.isin(part, tgt)
        ch = inb & np.isin(L, ff)
        tl = B["maj"].copy()                                  # target label per part
        if a.fix_vote and len(tgt):
            Ev = P.edges(); pa_, pb_ = part[Ev["fa"]], part[Ev["fb"]]
            elv = np.linalg.norm(P.V[Ev["e"][:, 0]] - P.V[Ev["e"][:, 1]], axis=1)
            npart = len(B["area"]); isb = B["is_bump"]
            clean = isb & ((B["H"].max(1) / np.maximum(B["area"], 1e-12)) >= 0.9)
            dv = (pa_ != pb_)
            # votes[p, label] = border length shared with clean neighbour bumps of that majority label
            votes = np.zeros((npart, nl))
            for x, y in ((pa_[dv], pb_[dv]), (pb_[dv], pa_[dv])):
                ok_ = clean[y]
                np.add.at(votes, (x[ok_], B["maj"][y[ok_]]), elv[dv][ok_])
            nvote = 0
            for p_ in tgt:
                v = votes[p_]
                if v.sum() <= 0:
                    continue
                w_ = int(v.argmax())
                if w_ in fm and w_ != B["maj"][p_] and B["H"][p_, w_] >= a.bead_share * B["area"][p_]:
                    tl[p_] = w_; nvote += 1
            print(f"  fix vote: {nvote} bumps take their neighbours' label instead of the majority")
            ff = sorted(set(ff) | set(fm))
            ch = inb & np.isin(L, ff) & (L != tl[part])
        L2 = L.copy(); L2[ch] = tl[part[ch]]
        if a.fix_beads > 0 and fm:
            g = fm[0]; Ee = P.edges(); fa_, fb_ = Ee["fa"], Ee["fb"]
            el_ = np.linalg.norm(P.V[Ee["e"][:, 0]] - P.V[Ee["e"][:, 1]], axis=1)
            pa, pb = part[fa_], part[fb_]; dd = pa != pb
            npart = len(B["area"])
            gpart = B["maj"] == g                                 # gold parts (bumps or the strand body)
            bl = np.bincount(np.r_[pa[dd], pb[dd]], np.r_[el_[dd], el_[dd]], npart)
            gl = np.bincount(np.r_[pa[dd], pb[dd]], np.r_[el_[dd] * gpart[pb[dd]], el_[dd] * gpart[pa[dd]]], npart)
            gsh = B["H"][:, g] / np.maximum(B["area"], 1e-12)
            beads = np.flatnonzero(B["is_bump"] & (B["maj"] != g) & (B["area"] <= a.fix_beads) & (gsh >= a.bead_share)
                                   & (gl >= 0.2 * np.maximum(bl, 1e-12)))
            chb = np.isin(part, beads) & np.isin(L2, ff)
            L2[chb] = g; ch = ch | chb
            print(f"  fix beads: {len(beads)} small bumps -> {names[g]} ({float(P.area[chb].sum()):.2f} mm2)")
        z = dict(np.load(a.mesh)); z["l"] = L2.astype(z["l"].dtype) if "l" in z else L2
        np.savez_compressed(a.fix, **z)
        print(f"  fix: {int(ch.sum())} faces ({float(P.area[ch].sum()):.2f} mm2) in {len(tgt)} bumps -> majority; {a.fix}")
    n_p = sum(1 for f in findings if f.get("printable")) + sum(1 for e in edges.values() if e["printable"] and not
                                                               any(f["type"] == "edge_sawtooth" for f in findings))
    res = dict(mesh=str(a.mesh), bumps=bump_sum, edges=edges, findings=findings,
               printable=n_p, verdict="FAIL" if n_p else "PASS", seconds=round(time.time() - t0, 1))
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1, default=float))
    print(f"bump_gate {res['verdict']}: {n_p} printable findings in {res['seconds']} s")
    return 1 if n_p else 0


if __name__ == "__main__":
    sys.exit(main())

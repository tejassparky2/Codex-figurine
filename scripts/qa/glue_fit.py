"""Glue fit check for split (glued) figurines: run it on the two parts BEFORE any READY file (RULES 5.14,
owner 2026-12-14 "didnt you check glue and all when giving print file?").

Both npz in the SAME working frame (before any per-part turn/tilt), keys v, f, cap (cap = glue/sole cap faces).
Reports, and FAILS (exit 1) when:
  - the glue caps do not meet: cap-to-cap distance p95 > 0.05 mm;
  - the parts do not stand on one floor: floor z differ by > 0.05 mm;
  - the parts overlap: exact intersection volume (manifold3d boolean) > 0.5 mm3 (Tripo fuses bodies at contacts; the
    printed parts then cannot close).  The per-vertex ray test (trimesh) only LOCATES spots; it gives false positives
    next to the coincident glue caps and false negatives on self-crossing Tripo meshes (push_out.py looked clean by it
    and still overlapped 3.8 mm3).  Fix that worked (couple green saree 2026-12-14, 4.25 -> 0.08 mm3):
    color_v8/ready/carve.py B.npz A_recessed.npz OUT.npz (B minus A, A's caps recessed 0.04 mm), keep the largest body.
usage: glue_fit.py A.npz B.npz [--json out.json]
       glue_fit.py A.npz B.npz C.npz ... [--pairs] [--json out.json]     (3+ parts, or --pairs: PAIRWISE mode)
PAIRWISE mode (split into 3+ parts, e.g. saint | serpent fan | pot, 2026-12-14): every pair is checked by the exact
boolean (overlap <= 0.5 mm3) and, where the pair shares a joint (caps of A within 1 mm of caps of B), the cap gap
(p95 <= 0.05 mm). No one-floor rule (parts of one assembly may print on different plates) and no ray test (it ran out
of memory on 1 M-face parts and is only a locator). A pair with no facing caps is reported as "no joint".
--slide adds the ASSEMBLY test per joint (scripts/f1/pin_holes.py slide_search): the exact overlap after moving B 2 mm
over a sphere of directions; FAIL when no direction is free (> 0.5 mm3). Zero overlap at rest does NOT mean the parts
can be put together: saint|serpent r1 passed overlap 0.000 and still overlaps >= 269 mm3 in every direction (strands
half-buried in channels of the saint's back, 448 of 2133 mm2 of the joint faces against the best axis).
--clearance MAX (pairwise mode, saint tseg2 2026-12-16): the joint is DESIGNED with a glue gap, so the caps do not touch.
Replaces the p95 <= 0.05 limit by p95 <= MAX (e.g. 0.15); p5 / median / p95 / max are reported, read them: p5 = the tight rim,
median = the gap inside (a joint narrower than ~3 mm is all rim, its median is the rim value).  Without the option nothing
changes (coincident caps, p95 <= 0.05 mm).
names: --names saint,serpent,pot (default: file stems)."""
import sys, json, argparse
import numpy as np, trimesh
from scipy.spatial import cKDTree

ap = argparse.ArgumentParser(); ap.add_argument("parts", nargs="+"); ap.add_argument("--json")
ap.add_argument("--tol", type=float, default=0.1); ap.add_argument("--pairs", action="store_true")
ap.add_argument("--names"); ap.add_argument("--slide", action="store_true"); ap.add_argument("--clearance", type=float, help="MAX mm (p95) of a designed glue gap")
arg = ap.parse_args(); CLR = arg.clearance
if len(arg.parts) < 2: ap.error("give at least two parts")
if len(arg.parts) > 2 or arg.pairs:
    import itertools, os
    import manifold3d as m3
    names = arg.names.split(",") if arg.names else [os.path.splitext(os.path.basename(p))[0] for p in arg.parts]
    Z = {n: np.load(p) for n, p in zip(names, arg.parts)}
    mk = lambda z: m3.Manifold(m3.Mesh(vert_properties=np.array(z["v"], np.float32, order="C", copy=True),
                                       tri_verts=np.array(z["f"], np.uint32, order="C", copy=True)))
    M = {n: mk(z) for n, z in Z.items()}
    rep = {"mode": "pairwise", "parts": dict(zip(names, arg.parts))}; fails = []
    for n, m in M.items():
        rep[f"{n}_status"] = str(m.status()); rep[f"{n}_volume_mm3"] = round(m.volume(), 1)
    capc = {n: z["v"][z["f"][z["cap"].astype(bool)]].mean(1) if z["cap"].astype(bool).any() else np.zeros((0, 3)) for n, z in Z.items()}
    for a, b in itertools.combinations(names, 2):
        ov = abs((M[a] ^ M[b]).volume()); r = {"overlap_mm3": round(ov, 4)}
        if ov > 0.5: fails.append(f"{a}|{b} overlap {ov:.2f} mm3 (exact boolean)")
        if len(capc[a]) and len(capc[b]):
            for x, y in ((a, b), (b, a)):
                Vb, Fb = Z[y]["v"].astype(float), Z[y]["f"].astype(np.int64)[Z[y]["cap"].astype(bool)]
                near = cKDTree(capc[y]).query(capc[x], distance_upper_bound=1.0)[0] < 1.0
                if not near.any(): continue
                Vx, Fx = Z[x]["v"].astype(float), Z[x]["f"].astype(np.int64)[Z[x]["cap"].astype(bool)][near]
                pv = np.unique(Fx)
                d = trimesh.proximity.closest_point(trimesh.Trimesh(Vb, Fb, process=False), Vx[pv])[1]
                # 3+ parts: x's caps that sit ON a third part belong to that joint, not this one (saint|serpent glue
                # faces next to the pot are within 1 mm of the pot's caps; r4 saint 2026-12-14 false FAIL p95 0.43 mm)
                third = np.ones(len(pv), bool)
                for t in names:
                    if t in (x, y) or not Z[t]["cap"].astype(bool).any(): continue
                    Ft = Z[t]["f"].astype(np.int64)[Z[t]["cap"].astype(bool)]; Vt = Z[t]["v"].astype(float)
                    cand = cKDTree(Vt[Ft].mean(1)).query(Vx[pv], distance_upper_bound=1.0)[0] < 1.0
                    if cand.any():
                        dt = trimesh.proximity.closest_point(trimesh.Trimesh(Vt, Ft, process=False), Vx[pv][cand])[1]
                        third[np.flatnonzero(cand)[(dt < 0.06) | ((dt < d[cand]) if CLR else False)]] = False      # designed gap: the nearer part owns the point
                if (~third).any(): r[f"{x}_caps_on_a_third_part_skipped"] = int((~third).sum())
                if not third.any(): continue
                d = d[third]
                r[f"{x}_cap_to_{y}_cap_mm"] = {"faces": int(near.sum()), "median": round(float(np.median(d)), 4), "p95": round(float(np.percentile(d, 95)), 4), "p5": round(float(np.percentile(d, 5)), 4), "max": round(float(d.max()), 4)}
                if CLR:
                    if np.percentile(d, 95) > CLR: fails.append(f"{x} cap to {y} cap: designed gap p95 {np.percentile(d, 95):.3f} mm > {CLR}")
                elif np.percentile(d, 95) > 0.05: fails.append(f"{x} cap does not meet {y} cap (p95 {np.percentile(d, 95):.3f} mm)")
        if not any(k.endswith("_cap_mm") for k in r): r["joint"] = "no joint"
        elif arg.slide:
            # assembly test: is there a direction in which the parts come apart? (exact overlap after a 2 mm move)
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "f1"))
            from pin_holes import slide_search
            bd, bov, top = slide_search(M[a], M[b])
            r["slide_best_dir"] = [round(float(x), 4) for x in bd]; r["slide_overlap_mm3_at_2mm"] = round(bov, 3)
            r["slide_top5"] = top
            if bov > 0.5: fails.append(f"{a}|{b} cannot be assembled: every direction overlaps >= {bov:.2f} mm3 after a 2 mm slide (undercut joint)")
        rep[f"{a}|{b}"] = r
    rep["fails"] = fails; rep["result"] = "FAIL" if fails else "PASS"
    print(json.dumps(rep, indent=1))
    if arg.json: json.dump(rep, open(arg.json, "w"), indent=1)
    sys.exit(1 if fails else 0)
arg.a, arg.b = arg.parts
P = {"A": np.load(arg.a), "B": np.load(arg.b)}
rep = {"A": arg.a, "B": arg.b}; fails = []
fl = {k: float(z["v"][:, 2].min()) for k, z in P.items()}
rep["floor_z"] = fl
if abs(fl["A"] - fl["B"]) > 0.05: fails.append(f"floors differ {fl['A']:.3f} vs {fl['B']:.3f} mm")
seam = {}
for k, z in P.items():
    V, F = z["v"].astype(float), z["f"].astype(np.int64); c = V[F].mean(1)
    seam[k] = z["cap"].astype(bool) & (c[:, 2] > fl[k] + 1.5)
    rep[f"{k}_seam_cap_faces"] = int(seam[k].sum())
for a, b in (("A", "B"), ("B", "A")):
    Va, Fa = P[a]["v"].astype(float), P[a]["f"].astype(np.int64)
    if not seam[a].any() or not seam[b].any():
        fails.append(f"{a} or {b}: no glue cap faces"); continue
    pa = np.unique(Fa[seam[a]])
    tb = trimesh.Trimesh(P[b]["v"], P[b]["f"][seam[b]], process=False)
    d = trimesh.proximity.closest_point(tb, Va[pa])[1]
    rep[f"{a}_cap_to_{b}_cap_mm"] = {"median": round(float(np.median(d)), 4), "p95": round(float(np.percentile(d, 95)), 4)}
    if np.percentile(d, 95) > 0.05: fails.append(f"{a} cap does not meet {b} cap (p95 {np.percentile(d, 95):.3f} mm)")
    # outer surface of a inside b
    T = trimesh.Trimesh(P[b]["v"], P[b]["f"], process=False)
    capv = np.zeros(len(Va), bool); capv[np.unique(Fa[P[a]["cap"].astype(bool)])] = True
    near = np.where((cKDTree(P[b]["v"]).query(Va, distance_upper_bound=2.0)[0] < 2.0) & ~capv)[0]
    sd = np.concatenate([trimesh.proximity.signed_distance(T, Va[near[i:i + 30000]]) for i in range(0, len(near), 30000)]) \
        if len(near) else np.zeros(0)
    k = sd > arg.tol
    rep[f"{a}_inside_{b}"] = {"verts": int(k.sum()), "max_mm": round(float(sd.max()) if len(sd) else 0.0, 3),
                              "where": Va[near[k]].round(1)[:: max(1, int(k.sum()) // 8)].tolist()}
    if k.any(): fails.append(f"{a} surface inside {b}: {int(k.sum())} verts, up to {sd.max():.2f} mm")
try:
    import manifold3d as m3
    mm = lambda z: m3.Manifold(m3.Mesh(vert_properties=z["v"].astype(np.float32), tri_verts=z["f"].astype(np.uint32)))
    ov = abs((mm(P["A"]) ^ mm(P["B"])).volume()); rep["overlap_mm3"] = round(ov, 3)
    fails = [x for x in fails if " inside " not in x]          # exact volume decides; ray hits are locators
    if ov > 0.5: fails.append(f"parts overlap {ov:.2f} mm3 (exact boolean)")
except ImportError:
    rep["overlap_mm3"] = None
rep["fails"] = fails; rep["result"] = "FAIL" if fails else "PASS"
print(json.dumps(rep, indent=1))
if arg.json: json.dump(rep, open(arg.json, "w"), indent=1)
sys.exit(1 if fails else 0)

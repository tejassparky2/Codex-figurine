"""bare_edge.py: UNCOLOURED EDGES, found on the surface itself (no camera, no width limit, steep walls and undersides included).

Owner 2026-12-18, boy's brow in the family of 4: "Not checking uncolored edges correctly you and tool also?"  clay_check.py gave 0.0 mm2 there:
its "raised" test only knows features narrower than 1.4 mm (the brow pad is 2.1 mm wide) and it does not judge walls steeper than 60 deg,
exactly where the bare strip was.  This one follows the mesh:
  from every paint edge X | Y walk over the clay into X (geodesic, up to --reach mm).  If the clay has a valley (the foot of a raised part, a seam)
  at distance d, and the paint edge itself is NOT on a valley, then the strip of X between the paint edge and the valley lies on Y's clay:
  a bare wall under a brow / hair / collar, or a colour that runs past its foot.  The edge belongs ON the valley.
Findings = strips joined along the edge, >= --min-len mm long, >= --min-w mm wide (mean), >= --min-area mm2, turning >= --turn deg at the valley.

usage: python scripts/qa/bare_edge.py MODEL.npz OUT.json [--zone=x0,x1,y0,y1,z0,z1] [--names skin,black,...] [--pairs 0:1,...] [--circles c.json]
         [--sheet OUT.jpg --palette '#..,#..'] [--faces OUT.npz]      exit 2 = HOLD (findings left), 0 = PASS
--declared: designed spots (painted lashes / irises), same format: not counted.  kind: bare = the strip is a wall standing above the clay beyond the fold (uncoloured edge), spill = colour past its foot.
--circles [{"name","at":[x,y,z],"radius"}]: mm2 of strip inside each (the owner's circle must be FLAGGED on the old file, 0 on the fixed one).
--faces writes per model face: `to` = the colour the strip should get (-1 = leave), for scripts that paint it.
"""
from __future__ import annotations
import argparse, json, sys, time
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import dijkstra, connected_components
from scipy.spatial import cKDTree
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts" / "qa"), str(ROOT / "scripts"), str(ROOT)]


def strips(P, a, pairs=None, DEC=()):
    """-> list of findings, per-face target colour (-1 = leave)"""
    import clay_lines as CL
    E = P.edges(); fa, fb = E["fa"], E["fb"]; n = len(P.F); L = P.L
    N = CL.smooth_normals(P, E, a.sigma); D = P.cent[fb] - P.cent[fa]
    ke = np.einsum("ij,ij->i", N[fb] - N[fa], D) / (np.einsum("ij,ij->i", D, D) + 1e-12)
    el = np.linalg.norm(P.V[E["e"][:, 0]] - P.V[E["e"][:, 1]], axis=1); num = np.zeros(n); den = np.zeros(n)
    for f in (fa, fb): np.add.at(num, f, ke * el); np.add.at(den, f, el)
    K = num / (den + 1e-12)
    w = np.linalg.norm(D, axis=1) + 1e-9; same = L[fa] == L[fb]
    G = sparse.coo_matrix((np.r_[w[same], w[same]], (np.r_[fa[same], fb[same]], np.r_[fb[same], fa[same]])), shape=(n, n)).tocsr()
    to = np.full(n, -1); out = []; FIX = []
    diff = np.flatnonzero(~same); A = np.r_[fa[diff], fb[diff]]; B = np.r_[fb[diff], fa[diff]]; M = np.tile((P.V[E["e"][diff, 0]] + P.V[E["e"][diff, 1]]) / 2, (2, 1)); ln = np.tile(el[diff], 2)   # edge A | B, walking into B
    for y, x in sorted({(int(p), int(q)) for p, q in zip(L[A], L[B])}):
        if pairs and (y, x) not in pairs and (x, y) not in pairs: continue
        s = (L[A] == y) & (L[B] == x)
        if ln[s].sum() < a.min_len: continue
        src = np.unique(B[s]); dist, _, sr = dijkstra(G, directed=False, indices=src, min_only=True, limit=a.reach + .45, return_predecessors=True)
        f = np.flatnonzero(np.isfinite(dist)); 
        # groups of neighbouring paint edges: 0.2 mm cells along the edge
        c = P.cent[src]; _, g = np.unique(np.floor(c / a.cell).astype(np.int64), axis=0, return_inverse=True); g = np.ravel(g); gi = np.full(n, -1); gi[src] = g; ng = g.max() + 1; gf = gi[sr[f]]; d = dist[f]; kf = K[f]; ar = P.area[f]
        nb = 24; bi = np.minimum((d / (a.reach + .45) * nb).astype(int), nb - 1); H = lambda v: np.bincount(gf * nb + bi, v, ng * nb).reshape(ng, nb)
        sg = np.array([np.bincount(g, c[:, j], ng) for j in range(3)]).T / np.bincount(g, minlength=ng)[:, None]; q2 = cKDTree(sg).query_pairs(a.smooth, output_type="ndarray")      # pool each piece of edge with its neighbours: soft folds are noisy
        S = sparse.coo_matrix((np.r_[np.ones(ng), np.full(2 * len(q2), .7)], (np.r_[np.arange(ng), q2[:, 0], q2[:, 1]], np.r_[np.arange(ng), q2[:, 1], q2[:, 0]])), shape=(ng, ng)).tocsr(); H0 = H; H = lambda v: S @ H0(v)
        W = H(ar); mk = H(ar * kf) / np.maximum(W, 1e-9); mk[W < 1e-6] = 0; ctr = (np.arange(nb) + .5) * (a.reach + .45) / nb; NN = np.stack([H(ar * N[f, k]) for k in range(3)], -1)
        at0 = mk[:, ctr < .07].min(1) if (ctr < .07).any() else mk[:, 0]
        rng = (ctr >= a.min_w) & (ctr <= a.reach); v = np.where(rng, mk, 9).argmin(1); kv = mk[np.arange(ng), v]; dv = ctr[v]
        pre = np.array([(ctr < q - .04) & (ctr > q - .35) for q in dv]); post = np.array([(ctr > q + .04) & (ctr < q + .4) for q in dv])
        u = lambda m: (lambda t: t / np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9))((NN * m[..., None]).sum(1)); n0, n1 = u(pre), u(post); turn = np.degrees(np.arccos(np.clip((n0 * n1).sum(1), -1, 1)))
        CC = np.stack([H(ar * P.cent[f, j]) for j in range(3)], -1); cm = lambda m: (CC * m[..., None]).sum(1) / np.maximum((W * m).sum(1), 1e-9)[:, None]; first = ctr[None] < np.maximum(dv * .6, .07)[:, None]; drop = ((cm(first) - cm(np.abs(ctr[None] - dv[:, None]) < .07)) * n1).sum(1)      # strip height over the clay beyond the fold
        bad = (kv < -a.k) & (turn >= a.turn) & (at0 > .6 * kv) & (((W > 0) & post).sum(1) > 1)
        if not bad.any(): continue
        strip = np.zeros(n, bool); strip[f] = bad[gf] & (d < dv[gf] - .5 * ctr[0])
        # join strips along the edge
        bg = np.flatnonzero(bad); pr = cKDTree(sg[bg]).query_pairs(a.cell * 1.9, output_type="ndarray"); nc, cl = connected_components(sparse.coo_matrix((np.ones(len(pr)), (pr[:, 0], pr[:, 1])), shape=(len(bg),) * 2), directed=False)
        lab = np.full(ng, -1); lab[bg] = cl; le = np.bincount(gi[B[s]], ln[s], ng); sf = strip[f]; sa = np.bincount(gf[sf], ar[sf], ng)
        dvs = {}
        for q in range(nc):
            m = lab == q; length = le[m].sum(); area = sa[m].sum(); width = area / max(length, 1e-6)
            if length < a.min_len or area < a.min_area or width < a.min_w: continue
            h = f[sf & m[np.clip(gf, 0, None)]]; w0 = sa[m]; ctrp = (sg[m] * w0[:, None]).sum(0) / max(w0.sum(), 1e-9); j = np.argmin(np.linalg.norm(P.cent[h] - ctrp, axis=1))
            kd = np.median(drop[m]) > a.drop
            if any(np.linalg.norm(P.cent[h][j] - np.array(z['at'])) < z['radius'] for z in DEC) or (a.bare and not kd): continue
            to[h] = y; near = np.ravel((S @ m.astype(float)) > 0); gm = np.flatnonzero(m); med = np.zeros(ng); med[gm] = [np.median(dv[gm[np.linalg.norm(sg[gm] - sg[k], axis=1) < .7]]) for k in gm]; dm = np.where(np.abs(dv - med) < .16, dv, med); wg = np.where(m, 1., .35)
            t1 = (S @ (np.where(m, dm, 0.) * wg)) / np.maximum(S @ wg, 1e-9); t1[~near] = 0; ff = near[gf] & (d < t1[gf] + .25); FIX.append(dict(y=y, x=x, f=f[ff], u=(t1[gf] - d)[ff]))      # fold distance, smoothed along the edge, running out to 0 at the ends
            out.append(dict(strip_of=x, belongs_to=y, at=P.cent[h][j].round(2).tolist(), normal=N[h][j].round(2).tolist(), length_mm=round(float(length), 2), width_mm=round(float(width), 2), area_mm2=round(float(area), 3), kind="bare" if np.median(drop[m]) > a.drop else "spill", drop_mm=round(float(np.median(drop[m])), 2), turn_deg=round(float(np.median(turn[m])), 0)))
    for r, q in zip(out, FIX): r["_fix"] = q
    out.sort(key=lambda r: -r["area_mm2"]); return out, to


def even(V, F, A, c0, x, y, sig=.16, near=.55, reach=1.5):
    """even out the x | y paint edge within `near` mm of the points c0: blur the two-colour map over the clay, cut it at one half.  A[0] = labels"""
    from pipeline.conforming_cut import split
    C = V[F].mean(1); L = A[0]; t = cKDTree(c0); d = np.full(len(F), 9.); bx = np.flatnonzero(((C > c0.min(0) - reach) & (C < c0.max(0) + reach)).all(1)); d[bx] = t.query(C[bx], distance_upper_bound=reach)[0]
    g = np.flatnonzero((d < reach) & np.isin(L, (x, y))); vi, inv = np.unique(F[g], return_inverse=True); f = inv.reshape(-1, 3); n = len(vi); P = V[vi]; T = P[f]; ar = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2 + 1e-9
    I, J, W = [], [], []
    for k in range(3):      # cotangent weights
        a, b, c = f[:, k], f[:, (k + 1) % 3], f[:, (k + 2) % 3]; u, v = P[a] - P[c], P[b] - P[c]; w = np.clip((u * v).sum(1) / np.maximum(np.linalg.norm(np.cross(u, v), axis=1), 1e-9), 0, 20) / 2; I += [a, b]; J += [b, a]; W += [w, w]
    G = sparse.coo_matrix((np.concatenate(W), (np.concatenate(I), np.concatenate(J))), shape=(n, n)).tocsr(); Lp = sparse.diags(np.asarray(G.sum(1)).ravel()) - G; M = np.zeros(n); r = np.zeros(n); sg = np.where(L[g] == y, 1., -1.)
    for k in range(3): np.add.at(M, f[:, k], ar / 3); np.add.at(r, f[:, k], ar / 3 * sg)
    from scipy.sparse.linalg import spsolve
    u = spsolve((sparse.diags(M) + sig ** 2 / 2 * Lp).tocsc(), r); sv = np.full(len(V), np.nan); ok = t.query(P)[0] < near; sv[vi[ok]] = u[ok]; tag = np.zeros(len(F), bool); tag[g] = True
    V2, F2, A2, *_ = split(V, F, sv, A + [tag]); fv = np.zeros(len(V2)); fv[:len(V)] = np.nan_to_num(sv, nan=9.); q = fv[F2]; w = np.flatnonzero(A2[-1] & (q.max(1) < 5)); lo, hi = q[w].min(1), q[w].max(1); L2 = A2[0].copy(); L2[w] = np.where(hi + lo > 0, y, x); return V2, F2, [L2] + list(A2[1:-1])


def repair(src, dst, P0, box, P, FX, pairs, only, R):
    """give every strip its colour: cut the mesh where walked distance = fold distance, then even the new edge out.  Shape unchanged."""
    from pipeline.conforming_cut import split
    z = np.load(src); V = z["v"].astype(float); F = z["f"].astype(np.int64); n0 = n = len(F); L = z["l"].astype(np.int16).copy(); ex = [k for k in z.files if k not in ("v", "f", "l") and z[k].shape[:1] == (n,)]; E = [z[k].copy() for k in ex]; mark = np.full(n, -1, np.int32); pal = []; top = np.full(n, -9.)
    for i, (q, r) in enumerate(zip(FX, R)):
        if (pairs and (q["x"], q["y"]) not in pairs) or (only is not None and i not in only): continue
        g = box[q["f"]]; b = q["u"] > top[g]; g = g[b]; top[g] = q["u"][b]; mark[g] = len(pal); pal.append((q["x"], q["y"]))
    g = np.flatnonzero(mark >= 0)
    if not len(g): print("nothing to repair"); return
    num = np.zeros(len(V)); den = np.zeros(len(V))
    for k in range(3): np.add.at(num, F[g, k], top[g]); np.add.at(den, F[g, k], 1)
    fld = np.where(den > 0, num / np.maximum(den, 1), np.nan); onedge = np.zeros(len(V), bool); Z = P0.edges(); m = L[Z["fa"]] != L[Z["fb"]]; onedge[Z["e"][m].ravel()] = True; fld[onedge & (den > 0) & (fld > -.1) & (fld < .04)] = .04      # on the old paint edge: never leave a sliver
    nv = len(V); V, F, A, *_ = split(V, F, fld, [L, mark] + E); mk = A[1]; fv = np.zeros(len(V)); fv[:nv] = np.nan_to_num(fld, nan=-9.); s = fv[F]; lo = s.min(1); hi = s.max(1); pal = np.array(pal); w = np.flatnonzero((mk >= 0) & (lo > -5) & (hi + lo > 0)); w = w[A[0][w] == pal[mk[w], 0]]; new = pal[mk[w]]; A[0] = A[0].copy(); A[0][w] = new[:, 1]; T = V[F[w]]; area = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2; C = T.mean(1)
    for x, y in sorted({tuple(q) for q in pal.tolist()}):
        c0 = C[(new[:, 0] == x) & (new[:, 1] == y)]
        if len(c0): V, F, A = even(V, F, list(A), c0, x, y)
    print("repaired mm2", round(float(area.sum()), 2), "faces", n0, "->", len(F)); np.savez(dst, v=V, f=F.astype(np.int32), l=A[0], **dict(zip(ex, A[2:])))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model"); ap.add_argument("out"); ap.add_argument("--zone"); ap.add_argument("--names"); ap.add_argument("--pairs"); ap.add_argument("--circles"); ap.add_argument("--declared"); ap.add_argument("--bare", action="store_true", help="only strips standing higher than the clay beyond the fold (uncoloured walls)"); ap.add_argument("--drop", type=float, default=.06); ap.add_argument("--smooth", type=float, default=.45); ap.add_argument("--sheet"); ap.add_argument("--palette"); ap.add_argument("--faces"); ap.add_argument("--fix", help="write a repaired model: each strip gets its colour, cut along the fold"); ap.add_argument("--fix-pairs", help="strip:colour, e.g. 0:1 = skin strips on black clay"); ap.add_argument("--fix-only", help="finding numbers (0 = first in the list)")
    ap.add_argument("--sigma", type=float, default=.15); ap.add_argument("--reach", type=float, default=1.0); ap.add_argument("--k", type=float, default=.5, help="valley strength 1/mm"); ap.add_argument("--turn", type=float, default=18)
    ap.add_argument("--cell", type=float, default=.2); ap.add_argument("--min-w", type=float, default=.1); ap.add_argument("--min-len", type=float, default=.8); ap.add_argument("--min-area", type=float, default=.12); ap.add_argument("--top", type=int, default=16)
    a = ap.parse_args(argv); t = time.time()
    from qa_az.core import Part
    import clay_lines as CL
    P0 = Part.load(a.model); P, box = P0, np.arange(len(P0.F))
    if a.zone: q = np.array([float(v) for v in a.zone.split(",")]).reshape(3, 2); P, box = CL.crop(P0, q[:, 0], q[:, 1])
    pairs = {tuple(int(v) for v in p.split(":")) for p in a.pairs.split(",")} if a.pairs else None
    DEC = json.load(open(a.declared)) if a.declared else []; R, to = strips(P, a, pairs, DEC.get('designed', []) if isinstance(DEC, dict) else DEC); nm = a.names.split(",") if a.names else None; name = lambda k: nm[k] if nm and k < len(nm) else str(k)
    for r in R: r["text"] = f"{name(r['strip_of'])} on {name(r['belongs_to'])} clay ({r['kind']})"
    res = dict(status="HOLD" if R else "PASS", findings=len(R), area_mm2=round(sum(r["area_mm2"] for r in R), 2), length_mm=round(sum(r["length_mm"] for r in R), 1), seconds=round(time.time() - t, 1), list=R)
    if a.circles:
        res["circles"] = [dict(name=c["name"], strip_mm2=round(float(P.area[(to >= 0) & (np.linalg.norm(P.cent - np.array(c["at"]), axis=1) < c["radius"])].sum()), 3)) for c in json.load(open(a.circles))]
    FX = [r.pop("_fix") for r in R]
    json.dump(res, open(a.out, "w"), indent=1); print({k: v for k, v in res.items() if k != "list"})
    for r in R[:a.top]: print(f"  {r['text']:34s} at {r['at']}  {r['length_mm']} x {r['width_mm']} mm, {r['area_mm2']} mm2, turn {r['turn_deg']:.0f}")
    if a.fix:
        repair(a.model, a.fix, P0, box, P, FX, {tuple(int(v) for v in p.split(":")) for p in a.fix_pairs.split(",")} if a.fix_pairs else None, [int(v) for v in a.fix_only.split(",")] if a.fix_only else None, R)
    if a.faces: T = np.full(len(P0.F), -1, np.int16); T[box] = to; np.savez(a.faces, to=T)
    if a.sheet:
        sys.path[:0] = [str(ROOT / "projects/saint_serpent_throne/color_v3/work/tools"), str(ROOT / "projects/saint_serpent_throne/color_v3/work")]
        import rv, cv2
        H = [h.strip() for h in a.palette.split(",")]; L2 = P0.L.copy(); T = np.full(len(P0.F), -1); T[box] = to; L2[T >= 0] = len(H); k0 = rv.Look(P0.V, P0.F, P0.L, H); k1 = rv.Look(P0.V, P0.F, L2, H + ["#FF00FF"]); rows = []
        for r in R[:a.top]:
            c = np.array(r["at"]); best = (-1, 0, 0)
            for el in (0, -35, 35, -60, 60):      # the view that shows most of the strip
                for yaw in range(-180, 180, 30):
                    q = np.asarray(k1.shot(c, 1.5, yaw, el, 60, mode="lit")[0])[..., :3].astype(int); nn = int(((q[..., 0] > 90) & (q[..., 2] > 90) & (q[..., 1] < 30) & (np.abs(q[..., 0] - q[..., 2]) < 25)).sum()) * (1 if abs(yaw) < 100 else .8); best = max(best, (nn, yaw, el))
            yaw, el = best[1:]; h = max(2.2, r["length_mm"] / 2 + .8); rows.append(np.hstack([np.asarray(rv.label(k.shot(np.array(r["at"]), h, yaw, el, 420, mode="lit")[0], f"{r['text']} {r['area_mm2']} mm2" if k is k0 else f"yaw {yaw:.0f} el {el:.0f}"))[..., :3] for k in (k0, k1)]))
        if rows: rows += [np.full_like(rows[0], 255)] * (-len(rows) % 3); cv2.imwrite(a.sheet, np.vstack([np.hstack(rows[i:i + 3]) for i in range(0, len(rows), 3)])[..., ::-1])
    return 2 if R else 0


if __name__ == "__main__": sys.exit(main())

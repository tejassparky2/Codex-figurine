"""Exact straight colour lines: cut the mesh along horizontal planes z = z0 (conforming: every crossing triangle is split,
cut points shared by both neighbours, so it stays watertight) and recolour a region by side.  Gemini's method for
razor-straight hems and stripes, without its micro-edge problem: a vertex within SNAP mm of the plane is moved onto it
instead of making a sliver next to it (playbook, army doctor v7: 400k micro edges after chained cuts).

    python planecut.py in.npz out.npz        (in: v, f, l, parent from whole_model.py / touchup.py)
uses views/straight_cuts.json (mom's stripe runs, grandma's hem top) and person.npy via parent.
"""
import json
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
SNAP = 0.012
RED, WHITE, GOLD = 6, 2, 7


def cut(V, F, keep, z0):
    """split triangles crossing z = z0. keep: per-face arrays carried to the pieces (list). Returns V, F, keep."""
    V = V.copy()
    s = V[:, 2] - z0
    near = np.abs(s) < SNAP
    V[near, 2] = z0; s[near] = 0.0
    sg = np.sign(s).astype(int)
    S = sg[F]
    cross3 = (S.min(1) < 0) & (S.max(1) > 0) & (S != 0).all(1)            # no vertex on the plane
    cross2 = (S.min(1) < 0) & (S.max(1) > 0) & (S == 0).any(1)            # one vertex on the plane
    if not (cross3.any() or cross2.any()):
        return V, F, keep
    edges = []
    # three-sign faces: rotate so the odd vertex is first
    i3 = np.flatnonzero(cross3); f3 = F[i3]; s3 = S[i3]
    odd = np.where(s3[:, 0] * s3[:, 1] > 0, 2, np.where(s3[:, 0] * s3[:, 2] > 0, 1, 0))
    r3 = np.stack([np.take_along_axis(f3, ((odd + j) % 3)[:, None], 1).ravel() for j in range(3)], 1)
    edges += [r3[:, [0, 1]], r3[:, [0, 2]]]
    # two-sign faces with one vertex on the plane: rotate so that vertex is first
    i2 = np.flatnonzero(cross2); f2 = F[i2]; s2 = S[i2]
    zero = np.argmax(s2 == 0, axis=1)
    r2 = np.stack([np.take_along_axis(f2, ((zero + j) % 3)[:, None], 1).ravel() for j in range(3)], 1)
    edges += [r2[:, [1, 2]]]
    E = np.sort(np.vstack(edges), 1)
    key = E[:, 0] * len(V) + E[:, 1]
    uk, inv = np.unique(key, return_inverse=True)
    ea, eb = uk // len(V), uk % len(V)
    t = s[ea] / (s[ea] - s[eb])
    P = V[ea] + (V[eb] - V[ea]) * t[:, None]
    P[:, 2] = z0
    base = len(V)
    V = np.vstack([V, P])

    def pid(x, y):
        a, b = np.minimum(x, y), np.maximum(x, y)
        return base + np.searchsorted(uk, a * (base) + b)

    o, a, b = r3[:, 0], r3[:, 1], r3[:, 2]
    pa, pb = pid(o, a), pid(o, b)
    new3 = [np.stack([o, pa, pb], 1), np.stack([pa, a, b], 1), np.stack([pa, b, pb], 1)]
    z_, a2, b2 = r2[:, 0], r2[:, 1], r2[:, 2]
    pab = pid(a2, b2)
    new2 = [np.stack([z_, a2, pab], 1), np.stack([z_, pab, b2], 1)]
    keepm = ~(cross3 | cross2)
    Fn = np.vstack([F[keepm]] + new3 + new2)
    out = []
    for arr in keep:
        out.append(np.concatenate([arr[keepm]] + [arr[i3]] * 3 + [arr[i2]] * 2))
    return V, Fn, out


def plane_list(cuts):
    return sorted(set([cuts["grandma_hem_top"], cuts.get("girl_hem", cuts["grandma_hem_top"])]
                      + [r[0] for r in cuts["mom_stripe_runs"][1:]] + list(cuts["mom_low"])
                      + ([cuts["boy_hem"]] if "boy_hem" in cuts else [])
                      + (list(cuts["mom_hem_stripe"]) if "mom_hem_stripe" in cuts else [])))


def apply(V, F, L, person_f, cuts):
    """all cuts, then the recolouring by side.  person_f: person per face (same length as F)."""
    planes = plane_list(cuts)
    keep = [L, person_f]
    for z0 in planes:
        V, F, keep = cut(V, F, keep, z0)
    L, person_f = keep
    L = L.copy()
    cz = V[F].mean(1)[:, 2]
    top = cuts["grandma_hem_top"]
    k = (person_f == 1) & np.isin(L, [RED, GOLD]) & (cz > top - 3) & (cz < top + 3)
    L[k] = np.where(cz[k] < top, GOLD, RED)
    cy = V[F].mean(1)[:, 1]
    lowf, lowb = cuts["mom_low"]
    if "girl_hem" in cuts:
        gk = (person_f == 3) & np.isin(L, [9, 2]) & (cz > 25) & (cz < 40)
        L[gk] = np.where(cz[gk] >= cuts["girl_hem"], 9, 2)
    if "boy_hem" in cuts:           # the boy's T-shirt hem: straight (art), white above, tan trousers below
        bk = (person_f == 5) & np.isin(L, [2, 8]) & (np.abs(cz - cuts["boy_hem"]) < 2.5)
        L[bk] = np.where(cz[bk] >= cuts["boy_hem"], 2, 8)
    mt = (person_f == 4) & np.isin(L, [RED, WHITE]) & (cz >= np.where(cy < -2, lowf, lowb)) & (cz < 92.0)
    for z0, z1, is_red in cuts["mom_stripe_runs"]:
        s = mt & (cz >= z0) & (cz < z1)
        L[s] = RED if is_red else WHITE
    if "mom_hem_stripe" in cuts:    # her top ends with a red stripe (art): straight top and bottom, trousers below
        b0, b1 = cuts["mom_hem_stripe"]
        mk = (person_f == 4) & np.isin(L, [RED, WHITE]) & (cz < b1) & (cz > b0 - 2.5)
        L[mk] = np.where(cz[mk] >= b0, RED, WHITE)
    # straight hem of her top: the band just under the first stripe is trouser white
    low = np.where(cy < -2, lowf, lowb)
    hem = (person_f == 4) & np.isin(L, [RED, WHITE]) & (cz < low) & (cz >= low - 1.5)
    L[hem] = WHITE
    if "grandma_cuffs" in cuts:
        L = cuff_fix(V, F, L, person_f, cuts["grandma_cuffs"])
    return V, F, L, person_f


def cuff_fix(V, F, L, person_f, legs, who=1, frm=0, to=2):
    """Grandma's rolled trouser cuffs (owner, back view R21): skin leaked onto the cuff's lower edge.  Per leg
    [x0, x1, z_edge]: above the cuff's lower edge (the step where the leg radius jumps ~7.0 -> 7.8 mm), every skin
    face that can be SEEN from outside (a ray along its outward horizontal normal, +-40 deg, level or 20 deg up from
    below, escapes) is cuff white; skin inside the trouser tube (the hidden ankle) stays skin."""
    from embreex import rtcore_scene as rtcs
    from embreex.mesh_construction import TriangleMesh
    c = V[F].mean(1)
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    scene = rtcs.EmbreeScene(); TriangleMesh(scene, V[F].astype(np.float32))
    L = L.copy()
    for x0, x1, ze in legs:
        idx = np.flatnonzero((person_f == who) & (L == frm) & (c[:, 0] > x0) & (c[:, 0] < x1)
                             & (c[:, 2] > ze + 0.03) & (c[:, 2] < ze + 4.0))
        if not len(idx):
            continue
        h = n[idx, :2].copy(); hn = np.linalg.norm(h, axis=1)
        ok = hn > 0.2
        idx, h = idx[ok], h[ok] / hn[ok, None]
        seen = np.zeros(len(idx), bool)
        for ang in (-40, 0, 40):
            a = np.deg2rad(ang); ca, sa = np.cos(a), np.sin(a)
            hx = h[:, 0] * ca - h[:, 1] * sa; hy = h[:, 0] * sa + h[:, 1] * ca
            for tilt in (0.0, -20.0):
                t = np.deg2rad(tilt)
                d = np.stack([hx * np.cos(t), hy * np.cos(t), np.full(len(idx), np.sin(t))], 1).astype(np.float32)
                o = (c[idx] + 0.02 * n[idx]).astype(np.float32)
                seen |= scene.run(o, d, output=1)["primID"] < 0
        L[idx[seen]] = to
        print(f"  cuff above z {ze}: {seen.sum()} visible skin faces -> white, {(~seen).sum()} hidden ankle faces kept")
    return L


if __name__ == "__main__":
    sys.path.insert(0, str(H.parents[2] / "scripts"))
    import meshops  # noqa: E402
    src, dst = sys.argv[1], sys.argv[2]
    z = np.load(src)
    V, F, L, par = z["v"].astype(float), z["f"].astype(np.int64), np.asarray(z["l"]).astype(int), np.asarray(z["parent"])
    person_f = np.load(H / "person.npy").astype(int)[par]
    cuts = json.loads((H / "views" / "straight_cuts.json").read_text())
    n0 = len(F)
    V2, F2, L2, _ = apply(V, F, L, person_f, cuts)
    # carry parent through the same cuts
    keep_par = par
    Vt, Ft = V, F
    for z0 in plane_list(cuts):
        Vt, Ft, (keep_par,) = cut(Vt, Ft, [keep_par], z0)
    _, area = meshops.face_normals_areas(V2, F2)
    e = np.sort(np.vstack([F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]]), 1)
    _, cnt = np.unique(e[:, 0] * len(V2) + e[:, 1], return_counts=True)
    el = np.linalg.norm(V2[e[:, 0]] - V2[e[:, 1]], axis=1)
    print(f"plane cuts: {n0} -> {len(F2)} faces; edges used != 2 times: {(cnt != 2).sum()}; "
          f"shortest edge {el.min() * 1000:.2f} um; area {area.sum():.4f} mm2 (was {meshops.face_normals_areas(V, F)[1].sum():.4f})")
    np.savez(dst, v=V2, f=F2.astype(np.int32), l=L2.astype(np.uint8), parent=keep_par)
    print("wrote", dst)

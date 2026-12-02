"""Family 70th: one closed, gluable part per person (owner rule: zero hand-painting -> split first).

The person seams (segment_people.py) are closed with MEMBRANES: a sheet spanning each seam loop (disc
triangulation in a circle parameter domain, interior vertices solved harmonic with the loop fixed), then
relaxed INSIDE the body: membrane vertices that poke out of the solid (exact test: embree ray parity) are
pulled back to 0.15 mm under the nearest surface and the sheet is re-smoothed, repeated until none poke out.
Each membrane is shared: one person gets it, the neighbour gets it reversed, so the parts mate exactly along
the glue face and never overlap.  Where three people meet (girl | grandma | dad: two junction vertices joined
by three seam paths), a straight spine between the junctions runs inside the body (checked) and three
membranes hang from it, one per pair.
Tried and dropped: pymeshlab close_holes (cannot close the girl|grandma|dad loop); carving with the
nearest-surface field (manifold booleans) - it hands interior pockets to the wrong person and cut dad's hand
off his arm.
Glue faces take the label of the nearest real face of the same part (never seen).

in:  printable.npz, person.npy (segment_people.py), labels.npy (label.py)
out: parts/<name>.npz  (v, f, l = finish label per face, cap = glue-face flag)  + a check line per part
"""
import os
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import manifold3d as m3
import pymeshlab as ml
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import spsolve
from scipy.spatial import Delaunay, cKDTree

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import meshops  # noqa: E402

H = Path(__file__).resolve().parent
NAMES = ["grandpa", "grandma", "dad", "girl", "mom", "boy"]
DEPTH = 0.15

# input: the FINISHED whole model (whole/final_cut.npz: v, f, l, parent -> printable face) so every part carries exactly
# the colours, eyes, specs and straight lines that were rendered; or the printable mesh with labels.npy (old default)
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else None
zp = np.load(H / "printable.npz")
OWN = {0: [0, 1, 2, 3, 4], 1: [0, 1, 2, 4, 6, 7], 2: [0, 1, 2, 8], 3: [0, 1, 2, 5, 9], 4: [0, 1, 2, 5, 6],
       5: [0, 1, 2, 3, 8]}
ALLOW = np.zeros((6, 10), bool)
for p_, cs_ in OWN.items():
    ALLOW[p_, cs_] = True


def fix_pinches(Vp, Fp, Bp, P):
    """seam vertices where one person's region touches itself (seam degree > 3) cannot be closed with membranes:
    give the faces round such a vertex to the person that holds most of them (a few hidden contact faces)."""
    P = P.copy()
    fa, fb, ev = meshops.face_adjacency(Fp, len(Vp))
    for _ in range(10):
        ok = (Bp[fa] == Bp[fb]) & (P[fa] != P[fb])
        deg = np.bincount(ev[ok].ravel(), minlength=len(Vp))
        bad = np.flatnonzero(deg > 3)
        if not len(bad):
            break
        for w in bad:
            ring = np.flatnonzero((Fp == w).any(1))
            P[ring] = np.bincount(P[ring]).argmax()
        print(f"person split: {len(bad)} pinch vertices -> ring faces to the majority person", flush=True)
    return P


if SRC:
    z = np.load(SRC)
    V0, F = z["v"].astype(float), z["f"].astype(np.int64)
    par = np.asarray(z["parent"]).astype(np.int64)
    B = zp["body"][par]
    pp0 = np.load(H / os.environ.get("PERSON_FILE", "person.npy")).astype(int)
    pp1 = fix_pinches(zp["v"].astype(float), zp["f"].astype(np.int64), zp["body"], pp0)
    person = pp1[par]
    if os.environ.get("PERSON_FINAL"):     # per FINAL face override (re-splits that follow colour cuts exactly)
        person = fix_pinches(V0, F, B, np.load(H / os.environ["PERSON_FINAL"]).astype(int))
    lab = np.asarray(z["l"]).astype(int)
    moved = (pp1 != pp0)[par]
    badc = ~ALLOW[person, lab]
    if badc.any():                         # faces that changed part take the nearest colour their new part owns
        cc_ = V0[F].mean(1)
        for p_ in np.unique(person[badc]):
            src_ = (person == p_) & ~badc
            tgt = (person == p_) & badc
            _, j_ = cKDTree(cc_[src_]).query(cc_[tgt], workers=-1)
            lab[tgt] = lab[src_][j_]
        print(f"pinch fix: {int(moved.sum())} faces changed part, {int(badc.sum())} recoloured to their part's colours")
else:
    V0, F, B = zp["v"].astype(float), zp["f"].astype(np.int64), zp["body"]
    par = np.arange(len(F))
    person = np.load(H / "person.npy").astype(int)
    lab = np.load(H / "labels.npy").astype(int)
N0, _ = meshops.face_normals_areas(V0, F)
C0 = V0[F].mean(1)
PARTS = H / os.environ.get("PARTS_OUT", "parts")
PARTS.mkdir(exist_ok=True)
VX = [V0]                     # vertex blocks: original + membrane interiors + spines
NV = [len(V0)]
MEM = []                      # (vertex ids of membrane interior, edges) for the relaxation


def add_verts(P):
    i0 = NV[0]
    VX.append(np.asarray(P, float)); NV[0] += len(P)
    return np.arange(i0, i0 + len(P))


def allv():
    return np.vstack(VX)


def membrane(loop):
    """loop: closed list of global vertex ids (no repeat).  Returns faces whose boundary runs in loop order."""
    P = allv()[loop]
    seg = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1)
    Lt = seg.sum()
    t = np.r_[0, np.cumsum(seg)[:-1]] / Lt * 2 * np.pi
    R = Lt / (2 * np.pi)
    h = max(np.median(seg) * 1.5, 0.25)
    bnd = R * np.c_[np.cos(t), np.sin(t)]
    g = np.arange(-R, R + h, h)
    gx, gy = np.meshgrid(g, g * np.sqrt(3) / 2)
    gx = gx + (np.arange(gx.shape[0])[:, None] % 2) * h / 2
    inner = np.c_[gx.ravel(), gy.ravel()]
    inner = inner[np.linalg.norm(inner, axis=1) < R - 0.6 * h]
    pts = np.vstack([bnd, inner])
    tri = Delaunay(pts).simplices
    a = pts[tri]
    ccw = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]) > 0
    tri[~ccw] = tri[~ccw][:, [0, 2, 1]]
    nb, ni = len(bnd), len(inner)
    e = np.unique(np.sort(np.vstack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), 1), axis=0)
    n = nb + ni
    W = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()
    W.data[:] = 1.0
    Lmat = diags(np.asarray(W.sum(1)).ravel()) - W
    X = np.zeros((ni, 3))
    if ni:
        Lii, Lib = Lmat[nb:, nb:].tocsc(), Lmat[nb:, :nb]
        for k in range(3):
            X[:, k] = spsolve(Lii, -Lib @ P[:, k])
    inner_ids = add_verts(X) if ni else np.zeros(0, int)
    ids = np.r_[np.asarray(loop), inner_ids]
    MEM.append((inner_ids, ids[e]))
    return ids[tri]


def walk(adj, start, nxt, stop):
    path = [start, nxt]
    while path[-1] not in stop and path[-1] != start:
        path.append([w for w in adj[path[-1]] if w != path[-2]][0])
    return path


def orient_for(faces_a, loop):
    """True if person a's faces contain the half-edge loop[0] -> loop[1] (then a needs the REVERSED membrane)."""
    u0, u1 = loop[0], loop[1]
    for f in faces_a[np.any(faces_a == u0, 1)]:
        for i in range(3):
            if f[i] == u0 and f[(i + 1) % 3] == u1:
                return True
    return False


class Inside:
    """exact point-in-solid for one closed body: ray parity along 3 directions (majority)."""
    def __init__(self, fmask):
        self.scene = rtcs.EmbreeScene()
        TriangleMesh(self.scene, V0[F[fmask]].astype(np.float32))
        self.tree = cKDTree(C0[fmask]); self.n = N0[fmask]; self.c = C0[fmask]

    def parity(self, P, d):
        P = P.astype(np.float32).copy(); cnt = np.zeros(len(P), int)
        D = np.tile(np.asarray(d, np.float32), (len(P), 1))
        live = np.arange(len(P))
        for _ in range(200):
            if not len(live):
                break
            r = self.scene.run(P[live], D[live], output=1)
            hit = r["primID"] >= 0
            cnt[live[hit]] += 1
            P[live[hit]] += D[live[hit]] * (r["tfar"][hit][:, None] + 1e-4)
            live = live[hit]
        return cnt % 2 == 1

    def __call__(self, P):
        dirs = [(0.5774, 0.5774, 0.5774), (-0.6, 0.8, 0.0), (0.0, -0.6, -0.8)]
        return np.sum([self.parity(P, d) for d in dirs], 0) >= 2


extra = defaultdict(list)      # person -> list of membrane face arrays (already oriented for that person)
first_mem = {}
for b in (1, 2):
    fm = B == b
    fa, fb, ev = meshops.face_adjacency(F, len(V0))
    ok = fm[fa] & fm[fb] & (person[fa] != person[fb])
    E, pa, pb = ev[ok], person[fa[ok]], person[fb[ok]]
    adj = defaultdict(set)
    pair_of = {}
    for (u, v), p, q in zip(E, pa, pb):
        adj[u].add(v); adj[v].add(u); pair_of[(min(u, v), max(u, v))] = (min(p, q), max(p, q))
    junction = {w for w, s in adj.items() if len(s) >= 3}
    assert all(len(adj[w]) == 3 for w in junction), "seam vertex of degree > 3"
    done, paths = set(), []
    m0 = len(MEM)
    for j in junction:
        for nxt in adj[j]:
            if (min(j, nxt), max(j, nxt)) in done:
                continue
            pth = walk(adj, j, nxt, junction)
            done.update((min(a_, b_), max(a_, b_)) for a_, b_ in zip(pth[:-1], pth[1:]))
            paths.append(pth)

    def attach(p, q, lp, mem, what):
        if orient_for(F[fm & (person == p)], lp):
            extra[p].append(mem[:, ::-1]); extra[q].append(mem)
        else:
            extra[p].append(mem); extra[q].append(mem[:, ::-1])
        print(f"body {b}: {what} {NAMES[p]}|{NAMES[q]} {len(lp)} verts -> membrane {len(mem)} faces", flush=True)

    for (u, v) in [tuple(e) for e in E]:
        if (min(u, v), max(u, v)) in done:
            continue
        lp = walk(adj, u, v, set())[:-1]
        done.update((min(a_, b_), max(a_, b_)) for a_, b_ in zip(lp, lp[1:] + lp[:1]))
        p, q = pair_of[(min(u, v), max(u, v))]
        attach(p, q, lp, membrane(lp), "loop")
    spine = np.zeros(0, int)
    if paths:
        assert len(junction) == 2 and len(paths) == 3, f"unsupported seam junction layout {len(junction)} {len(paths)}"
        J1, J2 = sorted(junction)
        paths = [p_ if p_[0] == J1 else p_[::-1] for p_ in paths]          # all run J1 -> J2
        Vall = allv()
        d = Vall[J1] - Vall[J2]
        ns = max(int(np.linalg.norm(d) / 0.3), 1)
        spine = add_verts([Vall[J2] + d * (k / ns) for k in range(1, ns)])  # J2 -> J1, interior points
        for pth in paths:
            p, q = pair_of[(min(pth[0], pth[1]), max(pth[0], pth[1]))]
            lp = list(pth) + list(spine)
            attach(p, q, lp, membrane(lp), "junction path + spine")
    # ---- relax this body's membranes inside the solid
    ins = Inside(fm)
    inner = np.concatenate([MEM[k][0] for k in range(m0, len(MEM))])
    inner = np.setdiff1d(inner, spine)
    edges = np.vstack([MEM[k][1] for k in range(m0, len(MEM))])
    Vall = allv()
    n = len(Vall)
    W = coo_matrix((np.ones(2 * len(edges)), (np.r_[edges[:, 0], edges[:, 1]], np.r_[edges[:, 1], edges[:, 0]])),
                   shape=(n, n)).tocsr()
    W.data[:] = 1.0
    deg = np.asarray(W.sum(1)).ravel()
    X = Vall.copy()
    for it in range(60):
        out = ~ins(X[inner])
        if it == 0:
            print(f"body {b}: membrane vertices outside the solid before relaxing: {out.sum()} of {len(inner)}")
        if not out.any() and it > 0:
            break
        idx = inner[out]
        _, j = ins.tree.query(X[idx], workers=-1)
        X[idx] = ins.c[j] - ins.n[j] * DEPTH
        avg = (W[inner] @ X) / deg[inner][:, None]
        X[inner] = X[inner] + 0.5 * (avg - X[inner])
    out = ~ins(X[inner])
    print(f"body {b}: membrane vertices outside after {it + 1} rounds: {out.sum()}", flush=True)
    VX[:] = [X]                            # relaxed positions replace the blocks

Vall = allv()
for p in range(6):
    own = F[person == p]
    caps = np.vstack(extra[p]) if extra[p] else np.zeros((0, 3), np.int64)
    faces = np.vstack([own, caps])
    cap = np.r_[np.zeros(len(own), bool), np.ones(len(caps), bool)]
    l = np.r_[lab[person == p], np.full(len(caps), -1)]
    if len(caps):
        cen = Vall[faces].mean(1)
        _, j = cKDTree(cen[~cap]).query(cen[cap], workers=-1)
        l[cap] = l[~cap][j]
    u, inv = np.unique(faces, return_inverse=True)
    f = inv.reshape(-1, 3)
    M = m3.Manifold(m3.Mesh(vert_properties=np.ascontiguousarray(Vall[u], np.float32),
                            tri_verts=np.ascontiguousarray(f, np.uint32)))
    ms = ml.MeshSet()
    ms.add_mesh(ml.Mesh(vertex_matrix=Vall[u], face_matrix=f.astype(np.int32)))
    ms.compute_selection_by_self_intersections_per_face()
    sel = ms.current_mesh().face_selection_array()
    _, a = meshops.face_normals_areas(Vall, faces)
    print(f"{NAMES[p]:8s} {len(faces):8d} faces  open edges {meshops.open_edge_count(f, len(u))}  bodies "
          f"{meshops.body_count(f, len(u))}  manifold {M.status().name}  vol {M.volume():8.0f} mm3  "
          f"glue {cap.sum():5d} faces ({a[cap].sum():6.1f} mm2)  self-intersecting: glue {int((sel & cap).sum())}, "
          f"surface {int((sel & ~cap).sum())}", flush=True)
    src = np.r_[par[person == p], np.full(len(caps), -1)]               # printable face per part face (-1 = glue)
    np.savez(PARTS / f"{NAMES[p]}.npz", v=Vall[u], f=f.astype(np.int32), l=l.astype(np.int16), cap=cap,
             src=src.astype(np.int64))

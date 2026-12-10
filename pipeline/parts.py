"""One closed, gluable part per person (owner rule 2026-12-01: several people in one model -> split and glue).

Promoted from projects/family_70th_birthday/color/build_parts.py; nothing here is a model coordinate.

The person seams are closed with MEMBRANES: a sheet across each seam loop (disc triangulation in a circle domain,
interior solved harmonic with the loop fixed), then relaxed INSIDE the body: membrane vertices that poke out of
the solid (embree ray parity) are pulled 0.15 mm under the nearest surface and the sheet is re-smoothed.  Each
membrane is shared: one person gets it, the neighbour gets it reversed, so the parts mate exactly along the glue
face and never overlap.  Where three people meet (two junction vertices joined by three seam paths) a straight
spine between the junctions carries three membranes, one per pair.

Before the split:
  islands   a small piece of one person lying inside another (it would become a second body, a loose sliver) goes
            to the neighbour with the longest shared border;
  pinches   seam vertices where a person's region touches itself (seam degree > 3) cannot be closed: the ring of
            faces goes to the majority person.
After the split `check_part` FAILS a part with open edges, more bodies than allowed, duplicate faces (a sliver that
repeats faces of the main body), a non-manifold status or a tiny/negative volume.  A failed part is never written.

Measured to fail, do not retry (family 70th): pymeshlab close_holes on a three-person loop; carving with the
nearest-surface field (manifold booleans) hands interior pockets to the wrong person.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import spsolve
from scipy.spatial import Delaunay, cKDTree

_SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))
import meshops  # noqa: E402

DEPTH_MM = 0.15             # membrane vertices are kept this far under the surface
MEMBRANE_OUT_MAX = 0.005   # share of glue-face vertices allowed to stay outside the solid after relaxing
ISLAND_SHARE = 0.05         # a person piece under this share of the person's area is an island, not a part


class SplitError(RuntimeError):
    pass


def face_components(F, nv, mask=None, same=None):
    """Connected components of faces over shared manifold edges; `same` (per-face key) must match across an edge."""
    fa, fb, _ = meshops.face_adjacency(F, nv)
    ok = np.ones(len(fa), bool)
    if mask is not None:
        ok &= mask[fa] & mask[fb]
    if same is not None:
        ok &= same[fa] == same[fb]
    g = coo_matrix((np.ones(ok.sum()), (fa[ok], fb[ok])), shape=(len(F), len(F)))
    return connected_components(g, directed=False)[1]


def fix_islands(V, F, person, share=ISLAND_SHARE, log=print):
    """Small pieces of a person go to the neighbouring person with the longest shared border.  Returns
    (person, moved faces, [(person, mm2, faces) of pieces too large to move: they will fail the body check])."""
    person = person.copy()
    _, area = meshops.face_normals_areas(V, F)
    fa, fb, ev = meshops.face_adjacency(F, len(V))
    elen = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
    moved, big = 0, []
    for _ in range(6):
        comp = face_components(F, len(V), same=person)
        ca = np.bincount(comp, weights=area)
        cp = np.zeros(len(ca), int)
        cp[comp] = person
        pa = np.bincount(person, weights=area, minlength=person.max() + 1)
        main = np.zeros(len(ca), bool)
        for p in np.unique(person):
            ids = np.flatnonzero(cp == p)
            main[ids[np.argmax(ca[ids])]] = True
        small = ~main & (ca < share * pa[cp])
        big = [(int(cp[c]), float(ca[c]), int((comp == c).sum())) for c in np.flatnonzero(~main & ~small)]
        if not small.any():
            break
        x = comp[fa] != comp[fb]
        border = defaultdict(float)
        for a, b, w in zip(np.r_[comp[fa[x]], comp[fb[x]]], np.r_[person[fb[x]], person[fa[x]]], np.r_[elen[x], elen[x]]):
            if small[a]:
                border[(int(a), int(b))] += w
        best = {}
        for (c, q), w in border.items():
            if q != cp[c] and w > best.get(c, (0, 0))[1]:
                best[c] = (q, w)
        if not best:
            break
        new = np.arange(len(ca))
        tgt = cp.copy()
        for c, (q, _) in best.items():
            tgt[c] = q
        ch = small[comp] & (tgt[comp] != person)
        person[ch] = tgt[comp][ch]
        moved += int(ch.sum())
        del new
    if moved:
        log(f"person split: {moved} island faces moved to the neighbouring person")
    return person, moved, big


def fix_pinches(V, F, person, body, log=print):
    person = person.copy()
    fa, fb, ev = meshops.face_adjacency(F, len(V))
    total = 0
    for _ in range(10):
        ok = (body[fa] == body[fb]) & (person[fa] != person[fb])
        deg = np.bincount(ev[ok].ravel(), minlength=len(V))
        bad = np.flatnonzero(deg > 3)
        if not len(bad):
            break
        for w in bad:
            ring = np.flatnonzero((F == w).any(1))
            person[ring] = np.bincount(person[ring]).argmax()
        total += len(bad)
    if total:
        log(f"person split: {total} pinch vertices -> ring faces to the majority person")
    return person


class _Inside:
    """Exact point-in-solid for one closed body: ray parity along 3 directions (majority)."""
    def __init__(self, V, F, C, N):
        from embreex import rtcore_scene as rtcs
        from embreex.mesh_construction import TriangleMesh
        self.scene = rtcs.EmbreeScene()
        TriangleMesh(self.scene, V[F].astype(np.float32))
        self.tree, self.n, self.c = cKDTree(C), N, C

    def parity(self, P, d):
        P = P.astype(np.float32).copy()
        cnt = np.zeros(len(P), int)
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


class _Builder:
    def __init__(self, V):
        self.blocks, self.n, self.mem = [np.asarray(V, float)], len(V), []

    def add(self, P):
        i0 = self.n
        self.blocks.append(np.asarray(P, float).reshape(-1, 3))
        self.n += len(self.blocks[-1])
        return np.arange(i0, self.n)

    def all(self):
        if len(self.blocks) > 1:
            self.blocks = [np.vstack(self.blocks)]
        return self.blocks[0]

    def membrane(self, loop):
        """loop: closed list of vertex ids (no repeat).  Faces whose boundary runs in loop order."""
        P = self.all()[loop]
        seg = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1)
        Lt = seg.sum()
        t = np.r_[0, np.cumsum(seg)[:-1]] / Lt * 2 * np.pi
        Rr = Lt / (2 * np.pi)
        h = max(np.median(seg) * 1.5, 0.25)
        bnd = Rr * np.c_[np.cos(t), np.sin(t)]
        g = np.arange(-Rr, Rr + h, h)
        gx, gy = np.meshgrid(g, g * np.sqrt(3) / 2)
        gx = gx + (np.arange(gx.shape[0])[:, None] % 2) * h / 2
        inner = np.c_[gx.ravel(), gy.ravel()]
        inner = inner[np.linalg.norm(inner, axis=1) < Rr - 0.6 * h]
        nxt = np.roll(bnd, -1, 0)
        for i in np.flatnonzero(seg > 2 * h):          # a long loop edge (across a sole cap) is a chord of the circle:
            d = nxt[i] - bnd[i]                        # keep the grid on the inner side of it, or the chord would
            nrm = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-30)   # not be an edge of the triangulation
            inner = inner[(inner - bnd[i]) @ nrm > 0.6 * h]
        pts = np.vstack([bnd, inner])
        tri = Delaunay(pts).simplices
        a = pts[tri]
        d1, d2 = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]
        cr = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
        tri = tri[np.abs(cr) > 1e-12]
        cr = cr[np.abs(cr) > 1e-12]
        tri[cr < 0] = tri[cr < 0][:, [0, 2, 1]]
        nb, ni = len(bnd), len(inner)
        e = np.unique(np.sort(np.vstack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), 1), axis=0)
        n = nb + ni
        W = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()
        W.data[:] = 1.0
        Lm = diags(np.asarray(W.sum(1)).ravel()) - W
        X = np.zeros((ni, 3))
        if ni:
            Lii, Lib = Lm[nb:, nb:].tocsc(), Lm[nb:, :nb]
            for k in range(3):
                X[:, k] = spsolve(Lii, -Lib @ P[:, k])
        inner_ids = self.add(X) if ni else np.zeros(0, int)
        ids = np.r_[np.asarray(loop), inner_ids]
        self.mem.append((inner_ids, ids[e]))
        return ids[tri]


def _walk(adj, start, nxt, stop):
    path = [start, nxt]
    while path[-1] not in stop and path[-1] != start:
        path.append([w for w in adj[path[-1]] if w != path[-2]][0])
    return path


def split(V, F, lab, person, names, allow=None, depth=DEPTH_MM, island_share=ISLAND_SHARE, log=print):
    """V, F: one or more closed bodies.  lab: finish label per face.  person: part index per face (into names).
    allow: {part index: [labels that part may carry]} - faces that change part take the nearest allowed colour.
    Returns (parts, report); parts[i] = dict(name, v, f, l, cap, src) with src = input face (-1 on glue faces)."""
    V = np.asarray(V, float)
    F = np.asarray(F, np.int64)
    lab = np.asarray(lab).astype(int).copy()
    person0 = np.asarray(person).astype(int)
    n_parts = len(names)
    if person0.min() < 0 or person0.max() >= n_parts:
        raise SplitError(f"person ids run {person0.min()}..{person0.max()}, but {n_parts} part names were given")
    body = face_components(F, len(V))
    report = {"bodies_in": int(body.max() + 1), "open_edges_in": meshops.open_edge_count(F, len(V)), "membranes": []}
    if report["open_edges_in"]:
        raise SplitError(f"input has {report['open_edges_in']} open edges: close the mesh before splitting")
    person, moved, big = fix_islands(V, F, person0, island_share, log)
    person = fix_pinches(V, F, person, body, log)
    person, moved2, big = fix_islands(V, F, person, island_share, log)
    report.update(island_faces_moved=moved + moved2, faces_changed_part=int((person != person0).sum()),
                  large_extra_pieces=[{"part": names[p], "mm2": round(a, 1), "faces": n} for p, a, n in big])
    if allow:
        A = np.zeros((n_parts, int(max(lab.max(), max(max(v) for v in allow.values()))) + 1), bool)
        for p, cs in allow.items():
            A[int(p), list(cs)] = True
        bad = ~A[person, lab]
        if bad.any():
            cen = V[F].mean(1)
            for p in np.unique(person[bad]):
                src, tgt = (person == p) & ~bad, (person == p) & bad
                if src.any():
                    lab[tgt] = lab[src][cKDTree(cen[src]).query(cen[tgt])[1]]
            report["recoloured_to_own_palette"] = int(bad.sum())
    N0, _ = meshops.face_normals_areas(V, F)
    C0 = V[F].mean(1)
    B = _Builder(V)
    extra = defaultdict(list)
    fa, fb, ev = meshops.face_adjacency(F, len(V))
    seam = person[fa] != person[fb]
    # which person owns the half-edge u -> v of a seam edge
    owner = {}
    for f_, g_, (u, v) in zip(fa[seam].tolist(), fb[seam].tolist(), ev[seam].tolist()):
        tri = F[f_].tolist()
        i = tri.index(u)
        if tri[(i + 1) % 3] == v:
            owner[(u, v)], owner[(v, u)] = int(person[f_]), int(person[g_])
        else:
            owner[(u, v)], owner[(v, u)] = int(person[g_]), int(person[f_])

    def attach(lp, what, b):
        p = owner[(lp[0], lp[1])]                 # p's surface runs lp[0] -> lp[1]: p needs the reversed sheet
        q = owner[(lp[1], lp[0])]
        mem = B.membrane(lp)
        extra[p].append(mem[:, ::-1])
        extra[q].append(mem)
        report["membranes"].append({"body": int(b), "kind": what, "between": [names[p], names[q]],
                                    "loop_verts": len(lp), "faces": int(len(mem))})
        log(f"body {b}: {what} {names[p]}|{names[q]} {len(lp)} verts -> membrane {len(mem)} faces")

    for b in np.unique(body[fa[seam]]) if seam.any() else []:
        sel = seam & (body[fa] == b)
        E = ev[sel]
        adj = defaultdict(set)
        for u, v in E.tolist():
            adj[u].add(v)
            adj[v].add(u)
        m0 = len(B.mem)
        spines = []
        # seam-graph components: a plain loop, or two junctions joined by three paths
        ids = {w: i for i, w in enumerate(adj)}
        g = coo_matrix((np.ones(len(E)), ([ids[u] for u in E[:, 0]], [ids[v] for v in E[:, 1]])),
                       shape=(len(ids), len(ids)))
        _, cl = connected_components(g, directed=False)
        groups = defaultdict(list)
        for w, i in ids.items():
            groups[cl[i]].append(w)
        for verts in groups.values():
            junction = sorted(w for w in verts if len(adj[w]) >= 3)
            if any(len(adj[w]) != 3 for w in junction):
                raise SplitError(f"body {b}: a seam vertex of degree > 3 is left after the pinch fix")
            if not junction:
                lp = _walk(adj, verts[0], next(iter(adj[verts[0]])), set())[:-1]
                attach(lp, "loop", b)
                continue
            if len(junction) != 2:
                raise SplitError(f"body {b}: {len(junction)} seam junctions in one seam network; only 'three people "
                                 f"meet along one line' (2 junctions, 3 paths) is supported. Move a person boundary "
                                 f"so that no more than three people meet there")
            J1, J2 = junction
            paths = [_walk(adj, J1, nx, set(junction)) for nx in adj[J1]]
            if len(paths) != 3 or any(p_[-1] != J2 for p_ in paths):
                raise SplitError(f"body {b}: unsupported seam junction layout")
            Va = B.all()
            d = Va[J1] - Va[J2]
            ns = max(int(np.linalg.norm(d) / 0.3), 1)
            spine = B.add([Va[J2] + d * (k / ns) for k in range(1, ns)])       # J2 -> J1, interior points
            spines.append(spine)
            for pth in paths:
                attach(list(pth) + list(spine), "junction path + spine", b)
        # ---- relax this body's membranes inside the solid
        fm = body == b
        ins = _Inside(V, F[fm], C0[fm], N0[fm])
        spine = np.concatenate(spines) if spines else np.zeros(0, int)
        X = B.all().copy()
        if len(spine):
            out_sp = int((~ins(X[spine])).sum())
            if out_sp:
                raise SplitError(f"body {b}: the spine between the junctions leaves the solid at {out_sp} points; "
                                 f"the three people do not share a solid neck there")
        inner = np.setdiff1d(np.concatenate([B.mem[k][0] for k in range(m0, len(B.mem))]), spine)
        if len(inner):
            edges = np.vstack([B.mem[k][1] for k in range(m0, len(B.mem))])
            n = len(X)
            W = coo_matrix((np.ones(2 * len(edges)), (np.r_[edges[:, 0], edges[:, 1]], np.r_[edges[:, 1], edges[:, 0]])),
                           shape=(n, n)).tocsr()
            W.data[:] = 1.0
            deg = np.asarray(W.sum(1)).ravel()
            first = None
            for it in range(60):
                out = ~ins(X[inner])
                if first is None:
                    first = int(out.sum())
                if not out.any():
                    break
                idx = inner[out]
                _, j = ins.tree.query(X[idx])
                X[idx] = ins.c[j] - ins.n[j] * depth
                avg = (W[inner] @ X) / deg[inner][:, None]
                X[inner] = X[inner] + 0.5 * (avg - X[inner])
            for d_ in (depth, depth / 2, depth / 4, depth / 8):       # what smoothing pushed back out: project only
                out = ~ins(X[inner])
                if not out.any():
                    break
                idx = inner[out]
                _, j = ins.tree.query(X[idx])                         # along the normal only: distinct vertices
                h_ = np.einsum("ij,ij->i", X[idx] - ins.c[j], ins.n[j])  # stay distinct (no duplicate faces)
                X[idx] = X[idx] - (h_ + d_)[:, None] * ins.n[j]
            left = int((~ins(X[inner])).sum())
            report.setdefault("membrane_vertices", 0)
            report["membrane_vertices"] += int(len(inner))
            log(f"body {b}: membrane vertices outside the solid: {first} of {len(inner)} before relaxing, {left} after")
            report.setdefault("membrane_outside_after", 0)
            report["membrane_outside_after"] += left
        B.blocks = [X]
    Va = B.all()
    parts = []
    for p in range(n_parts):
        own = F[person == p]
        caps = np.vstack(extra[p]) if extra[p] else np.zeros((0, 3), np.int64)
        faces = np.vstack([own, caps])
        if not len(faces):
            parts.append(None)
            continue
        cap = np.r_[np.zeros(len(own), bool), np.ones(len(caps), bool)]
        l = np.r_[lab[person == p], np.full(len(caps), -1)]
        if len(caps) and len(own):
            cen = Va[faces].mean(1)
            l[cap] = l[~cap][cKDTree(cen[~cap]).query(cen[cap])[1]]
        u, inv = np.unique(faces, return_inverse=True)
        src = np.r_[np.flatnonzero(person == p), np.full(len(caps), -1)]
        parts.append({"name": names[p], "v": Va[u], "f": inv.reshape(-1, 3).astype(np.int32), "l": l.astype(np.int16),
                      "cap": cap, "src": src.astype(np.int64)})
    parts, report["coincident_shells_dropped"] = drop_shells_on_neighbours(parts, log)
    parts = [clean_part(pt, log=log)[0] if pt is not None else None for pt in parts]
    report["parts"] = [check_part(pt) if pt is not None else {"name": names[i], "ok": False, "problems": ["no faces"]}
                       for i, pt in enumerate(parts)]
    whole = signed_volume(V, F)
    tot = sum(r.get("volume_mm3", 0) for r in report["parts"])
    report["volume_in_mm3"], report["volume_parts_mm3"] = round(whole, 1), round(tot, 1)
    # a few glue-face vertices can stay outside where the body is thinner than the depth; over 0.5 % is a failure
    out_share = report.get("membrane_outside_after", 0) / max(report.get("membrane_vertices", 0), 1)
    report["membrane_outside_share"] = round(out_share, 5)
    report["ok"] = all(r["ok"] for r in report["parts"]) and out_share <= MEMBRANE_OUT_MAX
    return parts, report


def signed_volume(V, F):
    P = V[F]
    return float(np.einsum("ij,ij->i", P[:, 0], np.cross(P[:, 1], P[:, 2])).sum() / 6.0)


def check_part(part, max_bodies=1):
    """The closed-part check.  FAILS on open edges, extra bodies, duplicate faces / a sliver that repeats the main
    body, a non-manifold status and a volume that is not positive."""
    V, F = np.asarray(part["v"], float), np.asarray(part["f"], np.int64)
    cap = np.asarray(part.get("cap", np.zeros(len(F), bool)))
    _, area = meshops.face_normals_areas(V, F)
    rep = {"name": part.get("name", ""), "faces": int(len(F)), "open_edges": meshops.open_edge_count(F, len(V)),
           "glue_faces": int(cap.sum()), "glue_mm2": round(float(area[cap].sum()), 1), "problems": []}
    # bodies by shared VERTICES (the way a slicer sees loose shells), largest first
    g = coo_matrix((np.ones(len(F) * 2), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), shape=(len(V), len(V)))
    comp = connected_components(g, directed=False)[1][F[:, 0]]
    ids, cnt = np.unique(comp, return_counts=True)
    order = np.argsort(-cnt)
    rep["bodies"] = int(len(ids))
    rep["body_faces"] = [int(c) for c in cnt[order][:6]]
    # duplicate faces: the same triangle twice, by vertex ids or by position (a copied sliver has its own vertices)
    key = np.sort(F, 1)
    dup_ids = len(F) - len(np.unique(key, axis=0))
    _, pid = np.unique(np.round(V, 4), axis=0, return_inverse=True)      # the same three POSITIONS twice
    pkey = np.sort(pid.ravel()[F], 1)
    dup_pos = len(F) - len(np.unique(pkey, axis=0))
    rep["duplicate_faces"] = int(max(dup_ids, dup_pos))
    if rep["open_edges"]:
        rep["problems"].append(f"{rep['open_edges']} open edges")
    if rep["bodies"] > max_bodies:
        main = comp == ids[order[0]]
        tree = cKDTree(V[F[main]].mean(1))
        notes = []
        for i in order[1:6]:
            m = comp == ids[i]
            dist, _ = tree.query(V[F[m]].mean(1))
            kind = "duplicates the main body" if np.median(dist) < 0.05 else "a loose piece"
            notes.append(f"{int(m.sum())} faces, {area[m].sum():.1f} mm2, {kind}")
        rep["problems"].append(f"{rep['bodies']} bodies, {max_bodies} allowed (extra: " + "; ".join(notes) + ")")
    if rep["duplicate_faces"]:
        rep["problems"].append(f"{rep['duplicate_faces']} duplicate faces")
    vol = signed_volume(V, F)
    rep["volume_mm3"] = round(vol, 1)
    if vol <= 0:
        rep["problems"].append(f"volume {vol:.1f} mm3 is not positive (inside out or empty)")
    try:
        import manifold3d as m3
        try:
            st = m3.Manifold(m3.Mesh(vert_properties=np.ascontiguousarray(V, np.float32),
                                     tri_verts=np.ascontiguousarray(F, np.uint32))).status().name
        except Exception as e:            # manifold3d >= 4.0 raises ManifoldError instead of returning a status
            st = type(e).__name__ + ": " + str(e).replace(" ", "")
        rep["manifold"] = st
        if st != "NoError":
            rep["problems"].append(f"manifold3d status {st}")
    except ImportError:
        rep["manifold"] = "not checked (manifold3d missing)"
    wnm, wdeg = weld_check(V, F)                 # what a slicer's vertex weld (0.1 um) would make of it
    rep["after_weld"] = {"non_manifold_edges": wnm, "degenerate_faces": wdeg}
    if wnm or wdeg:
        rep["problems"].append(f"after a slicer-style weld: {wnm} non-manifold edges, {wdeg} degenerate triangles "
                               f"(run clean_part)")
    if V[:, 2].min() < 1.0:                      # stands on the floor: the glue rule (RULES 5.7)
        from . import solecut as SC
        Vz = V.copy()
        Vz[:, 2] -= Vz[:, 2].min()
        rep["sole"] = SC.contact(Vz, F)
    rep["ok"] = not rep["problems"]
    return rep


WELD_MM, MICRO_MM, NUDGE_MM = 1e-4, 0.002, 0.003
# MICRO: 0.005 mm made a non-manifold edge on a real part, 0.002 mm did not (family 70th, 2026-12-02)


def weld_check(V, F):
    _, inv = np.unique(np.round(V / WELD_MM).astype(np.int64), axis=0, return_inverse=True)
    Fw = inv.ravel()[F]
    deg = (Fw[:, 0] == Fw[:, 1]) | (Fw[:, 1] == Fw[:, 2]) | (Fw[:, 0] == Fw[:, 2])
    _, _, cnt = meshops.unique_edges(Fw[~deg], int(inv.max()) + 1)
    return int((cnt > 2).sum()), int(deg.sum())


def clean_part(part, micro=MICRO_MM, nudge=NUDGE_MM, log=print):
    """Make a part survive a slicer's vertex weld (promoted from the family 70th fix_parts_topology.py, the barista
    EXP-094 recipe): collapse edges under `micro` (left by exact colour cuts), then push vertices that a 0.1 um weld
    would merge although they are distinct `nudge` mm inwards along their normal.  Per-face arrays are carried.
    Returns (part, report); the part is returned UNCHANGED when the clean-up would open it or make it worse."""
    V, F = np.asarray(part["v"], float).copy(), np.asarray(part["f"], np.int64).copy()
    per = {k: np.asarray(a) for k, a in part.items()
           if k not in ("v", "f", "name") and hasattr(a, "__len__") and len(a) == len(F)}
    nm0, dg0 = weld_check(V, F)
    rep = {"before": [nm0, dg0], "micro_edges": 0, "nudged": 0}
    if nm0 == 0 and dg0 == 0:
        rep["after"] = [0, 0]
        return part, rep
    vol0 = signed_volume(V, F)
    for _ in range(6):
        E = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]
        short = E[np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1) < micro]
        if not len(short):
            break
        n = len(V)
        _, lab = connected_components(coo_matrix((np.ones(len(short)), (short[:, 0], short[:, 1])), shape=(n, n)),
                                      directed=False)
        cnt = np.bincount(lab)
        sums = np.zeros((lab.max() + 1, 3))
        np.add.at(sums, lab, V)
        V = np.where((cnt[lab] > 1)[:, None], (sums / cnt[:, None])[lab], V)
        order = np.argsort(lab, kind="stable")
        first = np.r_[True, lab[order][1:] != lab[order][:-1]]
        repv = np.zeros(lab.max() + 1, np.int64)
        repv[lab[order][first]] = order[first]
        F = repv[lab][F]
        keep = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
        _, inv2, c2 = np.unique(np.sort(F, 1), axis=0, return_inverse=True, return_counts=True)
        keep &= c2[inv2.ravel()] == 1                              # both copies of a collapsed pair go
        F = F[keep]
        per = {k: a[keep] for k, a in per.items()}
        rep["micro_edges"] += int(len(short))
    _, inv, cnts = np.unique(np.round(V / WELD_MM).astype(np.int64), axis=0, return_inverse=True, return_counts=True)
    clash = cnts[inv.ravel()] > 1
    if clash.any():
        fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        vn = np.zeros_like(V)
        np.add.at(vn, F.ravel(), np.repeat(fn, 3, axis=0))
        vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12
        V[clash] -= nudge * vn[clash]
        rep["nudged"] = int(clash.sum())
    used, invf = np.unique(F, return_inverse=True)
    V, F = V[used], invf.reshape(-1, 3)
    nm1, dg1 = weld_check(V, F)
    rep["after"] = [nm1, dg1]
    vol1 = signed_volume(V, F)
    rep["volume_change_pct"] = round(100 * (vol1 - vol0) / vol0, 4) if vol0 else 0.0
    worse = meshops.open_edge_count(F, len(V)) > 0 or (nm1 + dg1) > (nm0 + dg0) or abs(rep["volume_change_pct"]) > 0.1
    rep["applied"] = not worse
    log(f"{part.get('name', 'part')}: weld check {nm0} non-manifold / {dg0} degenerate -> {nm1} / {dg1} "
        f"({rep['micro_edges']} micro edges collapsed, {rep['nudged']} vertices nudged)"
        + ("; NOT applied: it would open the part or make it worse" if worse else ""))
    if worse:
        return part, rep
    out = dict(part)
    out["v"], out["f"] = V, F.astype(np.int32)
    out.update(per)
    return out, rep


def _bodies(V, F):
    g = coo_matrix((np.ones(len(F) * 2), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), shape=(len(V), len(V)))
    comp = connected_components(g, directed=False)[1][F[:, 0]]
    ids, cnt = np.unique(comp, return_counts=True)
    return comp, ids[np.argsort(-cnt)]


def drop_shells_on_neighbours(parts, log=print, tol=0.05, max_faces=20000):
    """A loose shell of one part that lies ON another part's surface, or on its own main body (median gap under
    `tol` mm; family 70th: 976 faces at 0.008 mm), is dropped.  Any other loose shell stays and fails the check."""
    total = 0
    cens = [None if p is None else np.asarray(p["v"], float)[np.asarray(p["f"], np.int64)].mean(1) for p in parts]
    out = []
    for i, p in enumerate(parts):
        if p is None:
            out.append(p)
            continue
        F = np.asarray(p["f"], np.int64)
        comp, order = _bodies(np.asarray(p["v"]), F)
        if len(order) == 1:
            out.append(p)
            continue
        main = comp == order[0]
        keep = np.ones(len(F), bool)
        for c in order[1:]:
            m = comp == c
            if m.sum() > max_faces:
                continue
            for j, cj in enumerate(cens):
                if cj is None:
                    continue
                ref = cj[main] if j == i else cj
                if np.median(cKDTree(ref).query(cens[i][m])[0]) < tol:
                    keep &= ~m
                    log(f"{p['name']}: dropped a {int(m.sum())}-face shell lying on "
                        f"{'its own main body' if j == i else parts[j]['name']}")
                    break
        if keep.all():
            out.append(p)
            continue
        total += int((~keep).sum())
        q = dict(p)
        used, inv = np.unique(F[keep], return_inverse=True)
        q["v"], q["f"] = np.asarray(p["v"])[used], inv.reshape(-1, 3).astype(np.int32)
        for k, a in p.items():
            if k not in ("v", "f", "name") and hasattr(a, "__len__") and len(a) == len(F):
                q[k] = np.asarray(a)[keep]
        out.append(q)
    return out, total


def drop_extra_bodies(part, max_faces=5000):
    """Remove loose bodies of at most max_faces faces that DUPLICATE the main body (the family 70th sliver).  A loose
    piece that does not duplicate the main body is left alone: that is a split problem to fix, not to hide."""
    V, F = np.asarray(part["v"], float), np.asarray(part["f"], np.int64)
    g = coo_matrix((np.ones(len(F) * 2), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), shape=(len(V), len(V)))
    comp = connected_components(g, directed=False)[1][F[:, 0]]
    ids, cnt = np.unique(comp, return_counts=True)
    main = comp == ids[np.argmax(cnt)]
    tree = cKDTree(V[F[main]].mean(1))
    keep = main.copy()
    dropped = 0
    for i, c in zip(ids, cnt):
        m = comp == i
        if m[0] == main[0] and (m == main).all():
            continue
        dist, _ = tree.query(V[F[m]].mean(1))
        if c <= max_faces and np.median(dist) < 0.05:
            dropped += int(c)
        else:
            keep |= m
    if not dropped:
        return part, 0
    out = dict(part)
    used, inv = np.unique(F[keep], return_inverse=True)
    out["v"], out["f"] = V[used], inv.reshape(-1, 3).astype(np.int32)
    for k, a in part.items():
        if k not in ("v", "f", "name") and hasattr(a, "__len__") and len(a) == len(F):
            out[k] = np.asarray(a)[keep]
    return out, dropped

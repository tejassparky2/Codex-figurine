"""Exact MULTI-LABEL conforming mesh cut (Python port of ChatGPT QA round 2 `cut.cpp`).

Idea (Round2.md section 3, "What the exact cut guarantees"):
  K vertex score fields, larger wins.  Inside a triangle every score is linear in the barycentrics, so the region
  where label c wins is the intersection of the half-planes score_c >= score_b (b != c): a convex cell.  Every
  candidate label is clipped (a label can win inside a face without winning any corner).  A face whose three corner
  winners agree is uniform (each competitor loses at all three corners, so everywhere).
  Points on an original edge are keyed by (lo vertex, hi vertex, exact rational weight of hi) so both faces of the
  edge share one vertex: watertight, no T-junctions.  Each convex cell is triangulated by dynamic programming to
  maximise the minimum triangle quality Q = 4 sqrt(3) area / sum(edge^2).  Children carry their parent face id.

Exactness: scores are quantised to integers (int32 range like the C++, which takes round(dist_mm * 1e6)).
  * faces with exactly 2 candidate labels (almost all cut faces) are cut vectorised in numpy: one line, integer
    corner differences, edge weights as reduced int64 fractions;
  * faces with >= 3 candidates (triple junctions, interior winners: rare) are clipped exactly with Python
    `fractions.Fraction` (the GMP mpq of the C++), same tie rules.
Ties: lowest label id wins (argmax order).  Rejects any child with Q <= qmin (C++ behaviour) unless on_low="report".

API
  cut(V, F, S, qmin=0.01, face_arrays=None, scale=None, on_low="raise") -> V2, F2, labels, parent [, info]
  snap_scores(V, F, Q, tmin)   optional pre-pass: ties a vertex to the runner-up when the 2-label boundary crosses
                               an incident edge within tmin of it (moves the boundary <= tmin * edge length; removes
                               the near-corner slivers that make the exact cut reject real meshes)
  check_mesh(V, F)             directed-edge pairing (+ open-edge length), repeated edges, vertex links
"""
import time
from fractions import Fraction
import numpy as np

INT_LIM = 2 ** 30


def quantise(S, scale=None):
    """float scores -> int64 values inside int32 range; returns (Q, scale)."""
    S = np.asarray(S)
    if S.dtype.kind in "iu":
        Q = S.astype(np.int64)
        if np.abs(Q).max(initial=0) > 2 ** 31 - 1:
            raise ValueError("int32 scores required")
        return Q, 1.0
    S = S.astype(np.float64)
    if not np.isfinite(S).all():
        raise ValueError("non-finite scores")
    if scale is None:
        m = float(np.abs(S).max(initial=0))
        scale = INT_LIM / m if m > 0 else 1.0
    Q = np.rint(S * scale)
    if np.abs(Q).max(initial=0) > 2 ** 31 - 1:
        raise ValueError("scaled scores exceed int32")
    return Q.astype(np.int64), float(scale)


def quality(a, b, c):
    """Q = 4 sqrt(3) area / sum of squared edges, rows of points (n,3)."""
    u, v, w = b - a, c - a, c - b
    n = np.cross(u, v)
    return 2 * np.sqrt(3.0 * (n * n).sum(-1)) / ((u * u).sum(-1) + (v * v).sum(-1) + (w * w).sum(-1))


def _q1(a, b, c):
    u, v, w = b - a, c - a, c - b
    n = np.cross(u, v)
    den = u @ u + v @ v + w @ w
    return 2 * np.sqrt(3.0 * (n @ n)) / den if den > 0 else 0.0


def _dp_triangulate(pts):
    """C++ dynamic programme: maximise the minimum quality over fan diagonals; returns list of (i,r,j), best q."""
    l = len(pts)
    dp = [[0.0] * l for _ in range(l)]
    mid = [[-1] * l for _ in range(l)]
    for i in range(1, l):
        dp[i - 1][i] = 1.0
    for g in range(2, l):
        for i in range(0, l - g):
            j = i + g
            for r in range(i + 1, j):
                q = _q1(pts[i], pts[r], pts[j])
                if not np.isfinite(q):
                    continue
                z = min(dp[i][r], dp[r][j], q)
                if z > dp[i][j]:
                    dp[i][j] = z
                    mid[i][j] = r
    out = []

    def emit(i, j):
        if j <= i + 1:
            return
        r = mid[i][j]
        if r < 0:
            raise ValueError("degenerate cell")
        out.append((i, r, j))
        emit(i, r)
        emit(r, j)
    best = dp[0][l - 1]
    if mid[0][l - 1] < 0:
        return [], 0.0
    emit(0, l - 1)
    return out, best


def _reduce(num, den):
    num = np.asarray(num, np.int64)
    den = np.asarray(den, np.int64)
    neg = den < 0
    num = np.where(neg, -num, num)
    den = np.where(neg, -den, den)
    g = np.gcd(num, den)
    g[g == 0] = 1
    return num // g, den // g


def _edge_pos(V, keys):
    lo, hi, num, den = keys.T
    w = (num / den)[:, None]
    return V[lo] * (1 - w) + V[hi] * w


# ----------------------------------------------------------------------------------------------- exact (Fraction) path
F0, F1 = Fraction(0), Fraction(1)


def _exact_face(t, d3, cands):
    """t: 3 vertex ids, d3: list of 3 lists of python-int scores (per corner, per label), cands: sorted labels.
    Returns [(label, [ref,...]), ...] with refs ('c', i) | ('e', (lo,hi,num,den)) | ('i', (p0,p1,p2) Fractions)."""
    cells = []
    total = F0
    for c in cands:
        poly = [(F1, F0, F0), (F0, F1, F0), (F0, F0, F1)]
        for b in cands:
            if b == c:
                continue
            d = [d3[i][c] - d3[i][b] for i in range(3)]
            mx, mn = max(d), min(d)
            if mx <= 0 and (mn < 0 or b < c):
                poly = []
                break
            if mn >= 0:
                continue
            nxt = []
            prev = poly[-1]
            u = d[0] * prev[0] + d[1] * prev[1] + d[2] * prev[2]
            for p in poly:
                v = d[0] * p[0] + d[1] * p[1] + d[2] * p[2]
                if (u < 0 < v) or (u > 0 > v):
                    nxt.append(tuple((u * p[i] - v * prev[i]) / (u - v) for i in range(3)))
                if v >= 0:
                    nxt.append(p)
                prev, u = p, v
            poly = nxt
            if len(poly) < 3:
                break
        l = len(poly)
        if l < 3:
            continue
        area = F0
        for i in range(l):
            p, q = poly[i], poly[(i + 1) % l]
            area += p[0] * q[1] - p[1] * q[0]
        if area == 0:
            continue
        if area < 0:
            raise ValueError("orientation")
        total += area
        refs = []
        for p in poly:
            ref = None
            for i in range(3):
                if p[i] == 1:
                    ref = ("c", i)
                    break
            if ref is None:
                for i in range(3):
                    if p[i] == 0:
                        u_, v_ = (i + 1) % 3, (i + 2) % 3
                        if t[u_] > t[v_]:
                            u_, v_ = v_, u_
                        w = p[v_]
                        ref = ("e", (int(t[u_]), int(t[v_]), w.numerator, w.denominator))
                        break
            if ref is None:
                ref = ("i", p)
            refs.append(ref)
        cells.append((c, refs))
    if total != 1:
        raise ValueError("partition")
    return cells


# --------------------------------------------------------------------------------------------------------------- cut
def cut(V, F, S, qmin=0.01, face_arrays=None, scale=None, on_low="raise", return_info=False):
    """V (n,3), F (m,3), S (n,K) scores (float or int, larger wins).  Returns V2, F2, labels, parent
    (+ face_arrays mapped to children if given, + info dict if return_info)."""
    t0 = time.time()
    V = np.asarray(V, np.float64)
    F = np.asarray(F, np.int64)
    Q, scale = quantise(S, scale)
    n, K = Q.shape
    if len(V) != n or K < 2 or K > 64:
        raise ValueError("shape")
    W = Q.argmax(1)                      # first max = lowest id on ties
    wf = W[F]
    cutm = ~((wf[:, 0] == wf[:, 1]) & (wf[:, 1] == wf[:, 2]))
    R = np.flatnonzero(cutm)
    labels_uncut = wf[:, 0].copy()
    # candidate labels per cut face: c is out if some b never loses to it (C++ empty-cell rule)
    Qf = Q[F[R]]                         # (r,3,K)
    excl = np.zeros((len(R), K), bool)
    for c in range(K):
        for b in range(K):
            if b == c:
                continue
            d = Qf[:, :, c] - Qf[:, :, b]
            excl[:, c] |= (d.max(1) <= 0) & ((d.min(1) < 0) | (b < c))
    cand = ~excl
    ncand = cand.sum(1)
    if (ncand == 0).any():
        raise ValueError("no candidate label (impossible)")
    one = ncand == 1
    labels_uncut[R[one]] = cand[one].argmax(1)
    two = np.flatnonzero(ncand == 2)
    many = np.flatnonzero(ncand >= 3)
    t1 = time.time()

    # ---------------- 2-candidate faces, vectorised
    R2 = R[two]
    c2 = cand[two]
    la = c2.argmax(1)                                    # lower candidate
    lb = K - 1 - c2[:, ::-1].argmax(1)                  # higher candidate
    rows = np.arange(len(R2))
    d = Qf[two][rows[:, None], np.arange(3)[None, :], la[:, None]] - \
        Qf[two][rows[:, None], np.arange(3)[None, :], lb[:, None]]   # (r2,3) int64, max>0>min
    T2 = F[R2]
    # edge e joins corner e and corner (e+1)%3; crossing where signs strictly differ
    ecross = np.zeros((len(R2), 3), bool)
    ekeys = np.zeros((len(R2), 3, 4), np.int64)
    for e in range(3):
        i, j = e, (e + 1) % 3
        di, dj = d[:, i], d[:, j]
        x = ((di < 0) & (dj > 0)) | ((di > 0) & (dj < 0))
        ecross[:, e] = x
        gi, gj = T2[:, i], T2[:, j]
        swap = gi > gj
        lo = np.where(swap, gj, gi)
        hi = np.where(swap, gi, gj)
        dlo = np.where(swap, dj, di)
        dhi = np.where(swap, di, dj)
        num, den = _reduce(dlo, dlo - dhi)
        ekeys[:, e] = np.stack([lo, hi, num, den], 1)

    def clip(sign):
        """Sutherland-Hodgman of the corner triangle against sign*d >= 0; codes 0..2 corner, 3..5 edge e, -1 none."""
        dd = d * sign
        out = np.full((len(R2), 4), -1, np.int64)
        cnt = np.zeros(len(R2), np.int64)
        prev = 2
        for p in range(3):
            u, v = dd[:, prev], dd[:, p]
            m = ((u < 0) & (v > 0)) | ((u > 0) & (v < 0))
            out[rows[m], cnt[m]] = 3 + prev          # edge (prev, p) has index prev
            cnt += m
            m = v >= 0
            out[rows[m], cnt[m]] = p
            cnt += m
            prev = p
        return out, cnt

    # ---------------- >=3-candidate faces, exact
    t2 = time.time()
    exact_cells = []                                       # (face, label, refs)
    ex_keys = []
    for k in many:
        f = int(R[k])
        t = F[f]
        cl = [int(c) for c in np.flatnonzero(cand[k])]
        d3 = [[int(Q[t[i], c]) for c in range(K)] for i in range(3)]
        for lab, refs in _exact_face(t, d3, cl):
            exact_cells.append((f, lab, refs))
            for r in refs:
                if r[0] == "e":
                    ex_keys.append(r[1])
    t3 = time.time()

    # ---------------- shared edge vertices (both paths)
    k2 = ekeys[ecross]
    allk = np.concatenate([k2, np.asarray(ex_keys, np.int64).reshape(-1, 4)])
    if len(allk):
        uk, inv = np.unique(allk, axis=0, return_inverse=True)
        inv = inv.ravel()
    else:
        uk, inv = np.zeros((0, 4), np.int64), np.zeros(0, np.int64)
    if (uk[:, 2] <= 0).any() or (uk[:, 2] >= uk[:, 3]).any():
        raise ValueError("edge point not strictly inside its edge")
    Ve = _edge_pos(V, uk)
    eid = np.full((len(R2), 3), -1, np.int64)
    eid[ecross] = n + inv[:len(k2)]
    ex_eid = {}
    for key, g in zip(ex_keys, inv[len(k2):]):
        ex_eid[key] = n + int(g)
    Vlist = [V, Ve]
    nv = n + len(uk)

    # ---------------- triangulate 2-candidate cells
    children = []                                         # (tri (c,3), label (c,), parent (c,))
    corner_or_edge = np.concatenate([T2, eid], 1)          # code 0..2 corners, 3..5 edges
    for sign, lab in ((1, la), (-1, lb)):
        codes, cnt = clip(sign)
        if (cnt < 3).any() or (cnt > 4).any():
            raise ValueError("2-label clip produced a bad polygon")
        vid = np.where(codes >= 0, np.take_along_axis(corner_or_edge, np.clip(codes, 0, 5), 1), -1)
        tri = cnt == 3
        if tri.any():
            children.append((vid[tri, :3], lab[tri], R2[tri]))
        qd = np.flatnonzero(cnt == 4)
        if len(qd):
            Vall = np.concatenate(Vlist)
            a, b, c_, e_ = (Vall[vid[qd, i]] for i in range(4))
            # C++ DP order on a quad: r=1 -> triangles (0,1,3),(1,2,3); r=2 wins only if strictly better
            q1 = np.minimum(quality(a, b, e_), quality(b, c_, e_))
            q2 = np.minimum(quality(a, b, c_), quality(a, c_, e_))
            use2 = q2 > np.where(np.isfinite(q1), q1, -1)
            v = vid[qd]
            t_a = np.where(use2[:, None], v[:, [0, 1, 2]], v[:, [0, 1, 3]])
            t_b = np.where(use2[:, None], v[:, [0, 2, 3]], v[:, [1, 2, 3]])
            children.append((t_a, lab[qd], R2[qd]))
            children.append((t_b, lab[qd], R2[qd]))
    Vall = np.concatenate(Vlist)

    # ---------------- triangulate exact cells
    extra_V = []
    et, el, ep = [], [], []
    low_exact = 0
    last_face, local = -1, {}
    for f, lab, refs in exact_cells:
        if f != last_face:
            last_face, local = f, {}
        t = F[f]
        ids = []
        for r in refs:
            if r[0] == "c":
                ids.append(int(t[r[1]]))
            elif r[0] == "e":
                ids.append(ex_eid[r[1]])
            else:
                p = r[1]
                if p not in local:
                    local[p] = nv + len(extra_V)
                    extra_V.append(float(p[0]) * V[t[0]] + float(p[1]) * V[t[1]] + float(p[2]) * V[t[2]])
                ids.append(local[p])
        pts = [Vall[i] if i < len(Vall) else extra_V[i - len(Vall)] for i in ids]
        tris, best = _dp_triangulate(pts)
        if best < qmin:
            low_exact += 1
            if on_low == "raise" and _q1(V[t[0]], V[t[1]], V[t[2]]) > qmin:
                raise ValueError(f"sliver at source face {f} best quality {best}")
        for i, r_, j in tris:
            et.append((ids[i], ids[r_], ids[j]))
            el.append(lab)
            ep.append(f)
    if et:
        children.append((np.asarray(et, np.int64), np.asarray(el, np.int64), np.asarray(ep, np.int64)))
    if extra_V:
        Vall = np.concatenate([Vall, np.asarray(extra_V)])

    keep = np.ones(len(F), bool)
    keep[R2] = False
    keep[R[many]] = False
    src_keep = np.flatnonzero(keep)
    Fc = np.concatenate([c[0] for c in children]) if children else np.zeros((0, 3), np.int64)
    Lc = np.concatenate([c[1] for c in children]) if children else np.zeros(0, np.int64)
    Pc = np.concatenate([c[2] for c in children]) if children else np.zeros(0, np.int64)
    F2 = np.concatenate([F[keep], Fc]).astype(np.int64)
    L2 = np.concatenate([labels_uncut[keep], Lc]).astype(np.int64)
    P2 = np.concatenate([src_keep, Pc]).astype(np.int64)
    qc = quality(Vall[Fc[:, 0]], Vall[Fc[:, 1]], Vall[Fc[:, 2]]) if len(Fc) else np.ones(0)
    qp = quality(V[F[Pc, 0]], V[F[Pc, 1]], V[F[Pc, 2]]) if len(Fc) else np.ones(0)
    nlow = int((qc <= qmin).sum())
    new_low = (qc <= qmin) & (qp > qmin)                 # slivers made by the cut (parent itself was fine)
    nlow_new = int(new_low.sum())
    if nlow_new and on_low == "raise":
        bad = int(Pc[new_low][np.argmin(qc[new_low])])
        raise ValueError(f"sliver at source face {bad} best quality {float(qc[new_low].min()):.3g} "
                         f"({nlow_new} new children <= {qmin})")
    t4 = time.time()
    res = [Vall, F2, L2, P2]
    if face_arrays is not None:
        res.append([np.asarray(a)[P2] for a in face_arrays])
    if return_info:
        res.append(dict(faces=len(F), cut_faces=int(len(R2) + len(many)), two_label=int(len(R2)),
                        multi_label=int(len(many)), single_candidate=int(one.sum()), new_vertices=int(len(Vall) - n),
                        edge_vertices=int(len(uk)), interior_vertices=len(extra_V), children=int(len(Fc)),
                        min_child_q=float(qc.min()) if len(qc) else 1.0, low_q_children=nlow,
                        low_q_new=nlow_new, low_q_parent_faces=int(len(np.unique(Pc[qp <= qmin]))),
                        min_child_q_good_parent=float(qc[qp > qmin].min()) if (qp > qmin).any() else 1.0, scale=scale,
                        t_prefilter=t1 - t0, t_two=t2 - t1 + (t4 - t3), t_exact=t3 - t2, t_total=t4 - t0))
    return tuple(res)


# --------------------------------------------------------------------------------------------------------- snapping
def snap_scores(V, F, Q, tmin=0.05, rounds=3):
    """Integer scores Q (n,K) -> copy where every 2-label crossing of an edge with t < tmin from an end is moved onto
    that end (the end vertex's runner-up score is raised to tie its winner).  Moves the boundary <= tmin * edge."""
    Q = np.array(Q, np.int64, copy=True)
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    E = np.unique(np.sort(E, 1), axis=0)
    moved = 0
    for _ in range(rounds):
        W = Q.argmax(1)
        i, j = E[:, 0], E[:, 1]
        m = W[i] != W[j]
        i, j = i[m], j[m]
        wi, wj = W[i], W[j]
        mi = (Q[i, wi] - Q[i, wj]).astype(np.float64)       # >= 0: margin of i's winner over j's winner at i
        mj = (Q[j, wj] - Q[j, wi]).astype(np.float64)
        s = mi + mj
        with np.errstate(invalid="ignore", divide="ignore"):
            t = np.where(s > 0, mi / s, 0.5)
        a = (t < tmin) & (mi > 0)
        b = (t > 1 - tmin) & (mj > 0) & ~a
        if not (a.any() or b.any()):
            break
        # tie the near end: raise the other winner's score there to the end's max
        np.maximum.at(Q, (i[a], wj[a]), Q[i[a], wi[a]])
        np.maximum.at(Q, (j[b], wi[b]), Q[j[b], wj[b]])
        moved += int(a.sum() + b.sum())
    return Q, moved


def cut_robust(V, F, S, qmin=0.01, tmin=0.05, dmax=0.02, rounds=4, face_arrays=None, scale=None):
    """snap_scores(tmin) + cut; then, while the cut makes NEW slivers (child Q <= qmin from a parent with Q > qmin),
    tie the parent's corner nearest the 2-label boundary (distance <= dmax, in mesh units) and cut again.
    The boundary moves at most max(tmin * edge, dmax).  Returns cut(...) outputs + info (always)."""
    V = np.asarray(V, np.float64)
    F = np.asarray(F, np.int64)
    Q, scale = quantise(S, scale)
    Q, moved = snap_scores(V, F, Q, tmin=tmin)
    tied = 0
    for it in range(rounds + 1):
        out = cut(V, F, Q, qmin=qmin, face_arrays=face_arrays, on_low="report", return_info=True)
        info = out[-1]
        if info["low_q_new"] == 0 or it == rounds:
            break
        V2, F2, P2 = out[0], out[1], out[3]
        qc = quality(V2[F2[:, 0]], V2[F2[:, 1]], V2[F2[:, 2]])
        qp = quality(V[F[P2, 0]], V[F[P2, 1]], V[F[P2, 2]])
        pp = np.unique(P2[(qc <= qmin) & (qp > qmin)])
        W = Q.argmax(1)
        n_t = 0
        for f in pp:
            t = F[f]
            w = W[t]
            u = np.unique(w)
            if len(u) != 2:
                continue
            a_, b_ = int(u[0]), int(u[1])
            d = (Q[t, a_] - Q[t, b_]).astype(np.float64)
            p0, p1, p2 = V[t]
            e1, e2 = p1 - p0, p2 - p0
            G = np.array([[e1 @ e1, e1 @ e2], [e1 @ e2, e2 @ e2]])
            try:
                xy = np.linalg.solve(G, [d[1] - d[0], d[2] - d[0]])
            except np.linalg.LinAlgError:
                continue
            g = np.linalg.norm(xy[0] * e1 + xy[1] * e2)
            if g <= 0:
                continue
            dist = np.abs(d) / g
            dist[d == 0] = np.inf
            i = int(np.argmin(dist))
            if dist[i] > dmax:
                continue
            v = t[i]
            hi_, lo_ = (a_, b_) if d[i] > 0 else (b_, a_)
            Q[v, lo_] = Q[v, hi_]                      # tie at the corner: boundary passes through it
            n_t += 1
        tied += n_t
        if n_t == 0:
            break
    info.update(snap_moved=moved, sliver_ties=tied, robust_rounds=it)
    return out


# ------------------------------------------------------------------------------------------------------------ checks
def check_mesh(V, F, closed=True):
    """Directed-edge pairing: returns dict(open_edges, open_len, repeated, link_bad).  For a closed manifold all 0."""
    F = np.asarray(F, np.int64)
    n = int(max(len(V), F.max() + 1))
    i = F.ravel()
    j = F[:, [1, 2, 0]].ravel()
    key = i * n + j
    order = np.argsort(key, kind="stable")
    sk = key[order]
    repeated = int((np.diff(sk) == 0).sum())
    rev = j * n + i
    r = np.searchsorted(sk, rev)
    r = np.clip(r, 0, len(sk) - 1)
    has = sk[r] == rev
    open_len = float(np.linalg.norm(V[i[~has]] - V[j[~has]], axis=1).sum())
    link_bad = 0
    if closed and has.all() and not repeated:
        opp = order[r]
        nxt = opp - opp % 3 + (opp + 1) % 3
        ids = np.arange(len(i))
        low = ids.copy()
        cnt = np.bincount(i, minlength=n)
        for _ in range(int(cnt.max()).bit_length() + 1):
            low = np.minimum(low, low[nxt])
            nxt = nxt[nxt]
        link_bad = int((np.bincount(i[low == ids], minlength=n)[cnt > 0] != 1).sum())
    return dict(open_edges=int((~has).sum()), open_len=open_len, repeated=repeated, link_bad=link_bad)


def area(V, F):
    return 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)


def verify_cut(V, F, V2, F2, parent, closed=None):
    """Area per parent (relative error), zero-area children, flipped children, edge pairing vs input."""
    a0 = area(V, F)
    a2 = area(V2, F2)
    s = np.bincount(parent, weights=a2, minlength=len(F))
    rel = np.abs(s - a0) / np.maximum(a0, 1e-300)
    q0 = quality(V[F[:, 0]], V[F[:, 1]], V[F[:, 2]])
    good = q0 > 0.01
    n0 = np.cross(V[F[parent, 1]] - V[F[parent, 0]], V[F[parent, 2]] - V[F[parent, 0]])
    n2 = np.cross(V2[F2[:, 1]] - V2[F2[:, 0]], V2[F2[:, 2]] - V2[F2[:, 0]])
    c_in = check_mesh(V, F, closed=False)
    closed = c_in["open_edges"] == 0 if closed is None else closed
    c_out = check_mesh(V2, F2, closed=closed)
    qg = good[parent]
    return dict(area_rel_max=float(rel.max()), area_rel_max_goodparent=float(rel[good].max()) if good.any() else 0.0,
                zero_area=int((a2 <= 0).sum()), zero_area_goodparent=int(((a2 <= 0) & qg).sum()),
                flipped=int(((n0 * n2).sum(1) <= 0).sum()), flipped_goodparent=int((((n0 * n2).sum(1) <= 0) & qg).sum()), in_open=c_in["open_edges"], in_open_len=c_in["open_len"],
                out_open=c_out["open_edges"], out_open_len=c_out["open_len"], repeated=c_out["repeated"],
                link_bad=c_out["link_bad"])


if __name__ == "__main__":
    import sys
    z = np.load(sys.argv[1])
    out = cut(z["x"], z["f"], z["scores"], float(sys.argv[3]) if len(sys.argv) > 3 else 0.01, return_info=True)
    print(out[-1])
    np.savez(sys.argv[2], x=out[0], f=out[1], labels=out[2], source=out[3])

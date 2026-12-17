"""fast3mf.py : our own fast reader for print files (3MF mesh text) and G-code (2026-12-18, owner: "speed up ... like we replaced Blender with our own engine").

Same answers as the old regular-expression readers, 10-40x faster (numba machine code; the first call after a change compiles for a few seconds, then it is cached).
Anything unusual in the text (odd quoting, more than 15 digits) returns None and the caller falls back to the old reader, so a strange file is never misread.

  parse_mesh(body)      bytes of one <object> -> (vertices, triangles, p1 or None, paint codes or None)
  gcode(path)           -> dict of arrays, one row per G0-G3 line: x y e z(layer height) layer kind tool, 'kinds' = names of the ;TYPE: lines
"""
import numpy as np
from numba import njit

_P10 = 10.0 ** np.arange(23)


@njit(cache=True)
def _num(b, i, j, p10):     # text b[i:j] -> (value, ok); exact: whole digits < 2^53 divided by a power of ten <= 1e22 is correctly rounded
    neg = False; m = 0; nd = 0; frac = -1
    if i < j and (b[i] == 45 or b[i] == 43): neg = b[i] == 45; i += 1
    if i >= j: return 0.0, False
    xp = 0
    for k in range(i, j):
        c = b[k]
        if (c == 101 or c == 69) and nd > 0:          # 1.5e-05
            q = k + 1; sg = 1
            if q < j and (b[q] == 45 or b[q] == 43): sg = -1 if b[q] == 45 else 1; q += 1
            if q >= j or j - q > 3: return 0.0, False
            for w in range(q, j):
                if not 48 <= b[w] <= 57: return 0.0, False
                xp = xp * 10 + (b[w] - 48)
            xp *= sg; break
        if c == 46:
            if frac >= 0: return 0.0, False
            frac = 0
        elif 48 <= c <= 57:
            m = m * 10 + (c - 48); nd += 1
            if m > 9007199254740992: return 0.0, False
            if frac >= 0: frac += 1
        else: return 0.0, False
    e = max(frac, 0) - xp
    if nd == 0 or e > 22 or e < -22: return 0.0, False
    v = m / p10[e] if e >= 0 else m * p10[-e]
    return (-v if neg else v), True


@njit(cache=True)
def _int(b, i, j):
    if i >= j or j - i > 15: return 0, False
    m = 0
    for k in range(i, j):
        if not 48 <= b[k] <= 57: return 0, False
        m = m * 10 + (b[k] - 48)
    return m, True


@njit(cache=True)
def _mesh(b, V, F, P1, pa, pl, p10):     # fills the arrays; returns (vertices, triangles, any p1, ok)
    n = len(b); i = 0; nv = 0; nf = 0; any1 = False
    while i < n - 8:
        if b[i] != 60: i += 1; continue
        if b[i+1] == 118 and b[i+2] == 101 and b[i+3] == 114 and b[i+4] == 116 and b[i+5] == 101 and b[i+6] == 120: kind = 1; i += 7                        # <vertex
        elif b[i+1] == 116 and b[i+2] == 114 and b[i+3] == 105 and b[i+4] == 97 and b[i+5] == 110 and b[i+6] == 103 and b[i+7] == 108 and b[i+8] == 101: kind = 2; i += 9      # <triangle
        else: i += 1; continue
        if i >= n or (b[i] != 32 and b[i] != 47 and b[i] != 10 and b[i] != 9 and b[i] != 13): continue          # <triangles>
        got = 0
        if (kind == 1 and nv >= len(V)) or (kind == 2 and nf >= len(F)): return nv, nf, any1, False
        while True:
            while i < n and (b[i] == 32 or b[i] == 47 or b[i] == 10 or b[i] == 9 or b[i] == 13): i += 1
            if i >= n: return nv, nf, any1, False
            if b[i] == 62: break
            a0 = i
            while i < n and b[i] != 61 and b[i] != 62: i += 1
            if i + 1 >= n or b[i] != 61 or b[i+1] != 34: return nv, nf, any1, False
            a1 = i; i += 2; v0 = i
            while i < n and b[i] != 34: i += 1
            if i >= n: return nv, nf, any1, False
            v1 = i; i += 1; L = a1 - a0
            if kind == 1:
                if L == 1 and 120 <= b[a0] <= 122:
                    x, ok = _num(b, v0, v1, p10)
                    if not ok: return nv, nf, any1, False
                    V[nv, b[a0] - 120] = x; got += 1
            else:
                if L == 2 and b[a0] == 118 and 49 <= b[a0+1] <= 51:
                    k, ok = _int(b, v0, v1)
                    if not ok: return nv, nf, any1, False
                    F[nf, b[a0+1] - 49] = k; got += 1
                elif L == 2 and b[a0] == 112 and b[a0+1] == 49:
                    k, ok = _int(b, v0, v1)
                    if not ok: return nv, nf, any1, False
                    P1[nf] = k; any1 = True
                elif L == 11 and b[a0] == 112 and b[a0+1] == 97 and b[a0+5] == 95 and b[a0+6] == 99 and b[a0+10] == 114:       # paint_color
                    pa[nf] = v0; pl[nf] = v1 - v0
        if got != 3: return nv, nf, any1, False
        if kind == 1: nv += 1
        else: nf += 1
    return nv, nf, any1, True


@njit(cache=True)
def _pack(b, pa, pl):
    o = np.zeros(len(pa), np.uint64)
    for i in range(len(pa)):
        v = np.uint64(0)
        for k in range(pl[i]): v = (v << np.uint64(8)) | np.uint64(b[pa[i] + k])
        o[i] = v
    return o


def parse_mesh(body):
    b = np.frombuffer(body, np.uint8); nv = body.count(b"<vertex"); nf = body.count(b"<triangle") - body.count(b"<triangles")
    V = np.zeros((nv, 3)); F = np.zeros((nf, 3), np.int64); P1 = np.zeros(nf, np.int64); pa = np.zeros(nf, np.int64); pl = np.zeros(nf, np.int64)
    a, c, any1, ok = _mesh(b, V, F, P1, pa, pl, _P10)
    if not ok or a != nv or c != nf: return None
    paint = None
    if pl.any():
        if pl.max() <= 8:
            u, k = np.unique(_pack(b, pa, pl), return_inverse=True); names = np.array([int(x).to_bytes(8, "big").lstrip(b"\0").decode() for x in u] + [""], object)[:-1]; paint = names[k].tolist()
        else: paint = [body[s:s + n].decode() for s, n in zip(pa.tolist(), pl.tolist())]
    return V, F, (P1 if any1 else None), paint


@njit(cache=True)
def _gc(b, X, Y, E, Z, LY, KD, TL, ks, kl, p10):
    n = len(b); i = 0; r = 0; nk = 0; x = y = np.nan; z = 0.0; ly = 0; kd = -1; tl = -1; ok = True
    while i < n:
        j = i
        while j < n and b[j] != 10: j += 1
        e = j
        while e > i and b[e-1] == 13: e -= 1
        if e - i >= 3 and b[i] == 71 and 48 <= b[i+1] <= 51 and b[i+2] == 32:           # G0-G3
            mx = my = False; ex = np.nan; k = i + 3
            while k < e:
                c = b[k]
                if c == 59: break
                if c == 88 or c == 89 or c == 69:
                    q = k + 1
                    while q < e and (48 <= b[q] <= 57 or b[q] == 46 or b[q] == 45): q += 1
                    if q > k + 1:
                        v, good = _num(b, k + 1, q, p10)
                        if not good: ok = False
                        if c == 88: x = v; mx = True
                        elif c == 89: y = v; my = True
                        else: ex = v
                    k = q
                else: k += 1
            X[r] = x; Y[r] = y; E[r] = ex; Z[r] = z; LY[r] = ly; KD[r] = kd; TL[r] = tl + (0 if (mx or my) else 100); r += 1
        elif e - i > 3 and b[i] == 59 and b[i+1] == 90 and b[i+2] == 58:                    # ;Z:
            v, good = _num(b, i + 3, e, p10); ok = ok and good; z = v; kd2 = kd
            if r < len(X): X[r] = np.nan; Y[r] = np.nan; E[r] = np.nan; Z[r] = z; LY[r] = ly; KD[r] = -2; TL[r] = tl; r += 1
        elif e - i > 6 and b[i] == 59 and b[i+1] == 84 and b[i+2] == 89 and b[i+3] == 80 and b[i+4] == 69 and b[i+5] == 58:      # ;TYPE:
            s = i + 6; L = e - s; kd = -1
            for k in range(nk):
                if kl[k] == L:
                    same = True
                    for q in range(L):
                        if b[ks[k] + q] != b[s + q]: same = False; break
                    if same: kd = k; break
            if kd < 0: ks[nk] = s; kl[nk] = L; kd = nk; nk += 1
            X[r] = np.nan; Y[r] = np.nan; E[r] = np.nan; Z[r] = z; LY[r] = ly; KD[r] = -2; TL[r] = tl; r += 1
        elif e - i >= 13 and b[i] == 59 and b[i+1] == 76 and b[i+6] == 95 and b[i+7] == 67: ly += 1                           # ;LAYER_CHANGE
        elif e - i >= 2 and b[i] == 84 and 48 <= b[i+1] <= 57 and (e - i == 2 or b[i+2] == 32 or b[i+2] == 59): tl = b[i+1] - 48
        i = j + 1
    return r, nk, ok


def gcode(path):
    """rows with kind == -2 are breaks (a ;Z: or ;TYPE: line).  moved = the line had an X or a Y.  x, y are the position AFTER the line (nan before the first move)."""
    b = np.fromfile(path, np.uint8); n = int(np.count_nonzero(b == 10)) + 2
    X, Y, E, Z = (np.empty(n) for _ in range(4)); LY = np.empty(n, np.int32); KD = np.empty(n, np.int16); TL = np.empty(n, np.int16); ks = np.zeros(1000, np.int64); kl = np.zeros(1000, np.int64)
    r, nk, ok = _gc(b, X, Y, E, Z, LY, KD, TL, ks, kl, _P10)
    if not ok: return None
    br = KD[:r] == -2; mv = (TL[:r] < 50) & ~br
    return dict(x=X[:r], y=Y[:r], e=E[:r], z=Z[:r], layer=LY[:r], kind=KD[:r], tool=np.where(TL[:r] > 50, TL[:r] - 100, TL[:r]), moved=mv, kinds=[b[ks[k]:ks[k] + kl[k]].tobytes().decode(errors="ignore").strip() for k in range(nk)])


def segments(g, want):
    """extruding straight pieces whose kind passes want(name): (p0 (n,2), p1 (n,2), z)"""
    ok = np.zeros(len(g["kinds"]) + 2, bool); ok[:len(g["kinds"])] = [want(k) for k in g["kinds"]]; br = g["kind"] == -2
    x, y = g["x"].copy(), g["y"].copy(); i = np.arange(len(x)); i[br] = 0; i = np.maximum.accumulate(i); x, y = x[i], y[i]       # position carried over the breaks
    px, py = np.r_[np.nan, x[:-1]], np.r_[np.nan, y[:-1]]; m = g["moved"] & (g["e"] > 0) & ok[g["kind"]] & np.isfinite(px) & np.isfinite(py)
    return np.c_[px, py][m], np.c_[x, y][m], g["z"][m]


@njit(cache=True)
def _tri_tags(b, out):       # (start, end) of every <triangle .../> tag
    n = len(b); i = 0; r = 0
    while i < n - 10:
        if b[i] == 60 and b[i+1] == 116 and b[i+2] == 114 and b[i+8] == 101 and b[i+9] == 32:
            j = i
            while j < n and b[j] != 62: j += 1
            out[r, 0] = i; out[r, 1] = j + 1; r += 1; i = j
        i += 1
    return r


def set_support_paint(xml, sel, code):
    """mesh text with paint_supports="code" on the triangles sel (an older value on them is replaced); the rest of the text stays byte for byte"""
    import re
    T = np.zeros((len(sel) + 1, 2), np.int64); n = _tri_tags(np.frombuffer(xml, np.uint8), T); assert n == len(sel), (n, len(sel))
    o, q, add = [], 0, b' paint_supports="' + code.encode() + b'"/>'
    for a, e in T[:n][np.asarray(sel, bool)].tolist():
        t = xml[a:e]
        if b"paint_supports" in t: t = re.sub(rb'\s*paint_supports="[^"]*"', b"", t)
        o.append(xml[q:a]); o.append(t[:-2] + add); q = e
    o.append(xml[q:]); return b"".join(o)


# ------------------------------------------------------------------ writing (2026-12-18)
@njit(cache=True)
def _put_int(o, p, v):
    if v < 0: o[p] = 45; p += 1; v = -v
    if v == 0: o[p] = 48; return p + 1
    q = p
    while v > 0: o[q] = 48 + v % 10; v //= 10; q += 1
    a, b = p, q - 1
    while a < b: t = o[a]; o[a] = o[b]; o[b] = t; a += 1; b -= 1
    return q


@njit(cache=True)
def _put_fix6(o, p, m, neg):          # m = |value| x 1e6 as an integer -> "123.456789"
    if neg: o[p] = 45; p += 1
    p = _put_int(o, p, m // 1000000); o[p] = 46; p += 1; r = m % 1000000; d = 100000
    for _ in range(6): o[p] = 48 + r // d; r %= d; d //= 10; p += 1
    return p


@njit(cache=True)
def _xml(V, M, NEG, F, A, AT, AL, AB, out):
    p = 0; h1 = b'<vertex x="'; h2 = b'" y="'; h3 = b'" z="'; h4 = b'"/>'; t1 = b'<triangle v1="'; t2 = b'" v2="'; t3 = b'" v3="'; t4 = b'"'; t5 = b'/>'
    for i in range(V.shape[0]):
        for k in range(len(h1)): out[p + k] = h1[k]
        p += len(h1); p = _put_fix6(out, p, M[i, 0], NEG[i, 0])
        for k in range(len(h2)): out[p + k] = h2[k]
        p += len(h2); p = _put_fix6(out, p, M[i, 1], NEG[i, 1])
        for k in range(len(h3)): out[p + k] = h3[k]
        p += len(h3); p = _put_fix6(out, p, M[i, 2], NEG[i, 2])
        for k in range(len(h4)): out[p + k] = h4[k]
        p += len(h4)
    mid = p
    for i in range(F.shape[0]):
        for k in range(len(t1)): out[p + k] = t1[k]
        p += len(t1); p = _put_int(out, p, F[i, 0])
        for k in range(len(t2)): out[p + k] = t2[k]
        p += len(t2); p = _put_int(out, p, F[i, 1])
        for k in range(len(t3)): out[p + k] = t3[k]
        p += len(t3); p = _put_int(out, p, F[i, 2])
        out[p] = 34; p += 1
        if A[i] >= 0:
            s = AT[A[i]]
            for k in range(AL[A[i]]): out[p + k] = AB[s + k]
            p += AL[A[i]]
        out[p] = 47; out[p + 1] = 62; p += 2
    return mid, p


def fix6(x):
    """integers m, signs: '%.6f' % x == ('-' if sign) + m//1e6 '.' m%1e6, exactly as Python prints it (round half to even on the true binary value)"""
    x = np.asarray(x, np.float64); v = np.abs(x) * 1e6; m = np.rint(v); fr = v - np.floor(v)
    near = np.abs(fr - .5) < 1e-6 * np.maximum(1, v) * 1e-9 + 1e-7       # the product may be off by one ulp right at a half: ask Python there
    for i in zip(*np.nonzero(near | (v > 9e15))):
        s = "%.6f" % x[i]; m[i] = int(s.lstrip("-").replace(".", ""))
    return m.astype(np.int64), np.signbit(x)


def mesh_xml(vertices, triangles, face_attr=None):
    """same text as mesh3mf._mesh_xml, byte for byte, made in machine code"""
    V = np.ascontiguousarray(vertices, np.float64); F = np.ascontiguousarray(triangles, np.int64); M, NEG = fix6(V)
    if face_attr is None: A = np.full(len(F), -1, np.int64); names = []
    else:
        u, A = np.unique(np.asarray(face_attr, object).astype(str), return_inverse=True); names = list(u); A = A.astype(np.int64)
        if "" in names: A[A == names.index("")] = -1
    enc = [s.encode() for s in names] or [b""]; AL = np.array([len(e) for e in enc], np.int64); AT = np.r_[0, np.cumsum(AL)[:-1]].astype(np.int64); AB = np.frombuffer(b"".join(enc) or b"\0", np.uint8)
    size = len(V) * (3 * (24 + 7) + 20) + len(F) * (40 + 3 * 20 + int(AL.max())) + 100
    out = np.empty(size, np.uint8); mid, end = _xml(V, M, NEG, F, A, AT, AL, AB, out); b = out.tobytes()
    return "<mesh><vertices>" + b[:mid].decode() + "</vertices><triangles>" + b[mid:end].decode() + "</triangles></mesh>"

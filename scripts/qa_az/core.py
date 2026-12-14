"""qa_az core: the coloured part (v, f, l), its edge graph, palette names, findings and clustering.

Everything is in print millimetres. A part is one closed mesh with one filament label per face (our npz: v, f, l, or
V, F, L), optionally extra per-face arrays (protect, sem = semantic id, person).
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field, asdict
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.spatial import cKDTree

KNOWN = {  # hex -> name, for palettes given without names (shelf filaments of this repo)
    "E6BAA8": "skin", "DEA485": "skin", "B79A77": "skin", "C1A084": "skin",
    "0E0E10": "black", "141414": "black", "141416": "black",
    "FFFFFF": "white", "F4F4F4": "white", "F4F4F2": "white",
    "FFCC33": "gold", "D4AF37": "gold", "D9A520": "gold", "EFC13A": "gold",
    "854C83": "purple", "00B51B": "green", "BB1D11": "red", "C8202C": "red", "01387B": "blue", "F9A800": "orange",
    "7FB2E5": "lblue", "A0A0A0": "silver", "B9B9B9": "silver", "3B2216": "brown", "C49A6C": "tan", "F08CAA": "pink",
}


def hex_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def _name_of(h, i):
    h = h.lstrip("#").upper()[:6]
    if h in KNOWN:
        return KNOWN[h]
    r, g, b = hex_rgb(h)
    if max(r, g, b) < 60:
        return "black"
    if min(r, g, b) > 225:
        return "white"
    return f"c{i}"


@dataclass
class Palette:
    names: list
    hexes: list

    def idx(self, name):
        """label index of a name (first match), or None."""
        return self.names.index(name) if name in self.names else None

    @staticmethod
    def parse(spec, n_labels=None):
        """spec: "skin=#E6BAA8,black=#0E0E10,..." | "#E6BAA8,#0E0E10" | a JSON file (list of hex, {"names","hexes"},
        or a circles.json-style {"palette": {name: hex | [hex,...]}}) | None (generic names)."""
        if spec is None:
            n = n_labels or 1
            return Palette([f"c{i}" for i in range(n)], ["#%06X" % (0x202020 + 0x232323 * i % 0xFFFFFF) for i in range(n)])
        if isinstance(spec, (str, Path)) and Path(str(spec)).suffix.lower() == ".json" and Path(str(spec)).exists():
            d = json.loads(Path(spec).read_text())
            if isinstance(d, dict) and "palette" in d:
                d = d["palette"]
            if isinstance(d, dict) and "names" in d:
                return Palette(list(d["names"]), list(d["hexes"]))
            if isinstance(d, dict):
                names, hexes = [], []
                for k, v in d.items():
                    names.append(k); hexes.append(v[0] if isinstance(v, list) else v)
                return Palette(names, hexes)
            return Palette([_name_of(h, i) for i, h in enumerate(d)], list(d))
        names, hexes = [], []
        for i, tok in enumerate(str(spec).split(",")):
            tok = tok.strip()
            if "=" in tok:
                n, h = tok.split("=", 1)
            else:
                h = tok; n = _name_of(tok, i)
            names.append(n.strip()); hexes.append(h.strip() if h.strip().startswith("#") else "#" + h.strip())
        return Palette(names, hexes)


@dataclass
class Finding:
    check: str               # check id, e.g. "islands"
    kind: str                # e.g. "speck black in skin"
    at: list                 # 3D point, mm
    value: float             # measured value
    threshold: float         # limit
    unit: str = ""
    severity: float = 1.0    # ranking weight (>= 1 means over the limit)
    fail: bool = True        # False = warning / review only
    normal: list | None = None   # outward surface normal at the spot (for the crop camera)
    extra: dict = field(default_factory=dict)

    def as_dict(self):
        d = asdict(self)
        d["at"] = [round(float(x), 3) for x in self.at]
        if self.normal is not None:
            d["normal"] = [round(float(x), 3) for x in self.normal]
        d["value"] = round(float(self.value), 4); d["threshold"] = round(float(self.threshold), 4)
        d["severity"] = round(float(self.severity), 3)
        return d


class Part:
    """A coloured closed mesh with a cached edge graph."""

    def __init__(self, V, F, L, palette: Palette | None = None, extra=None, name="part"):
        self.V = np.ascontiguousarray(V, np.float64)
        self.F = np.ascontiguousarray(F, np.int64)
        self.L = np.ascontiguousarray(L, np.int64)
        self.name = name
        self.extra = extra or {}
        self.pal = palette or Palette.parse(None, int(self.L.max()) + 1 if len(self.L) else 1)
        T = self.V[self.F]
        cr = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        nn = np.linalg.norm(cr, axis=1)
        self.area = 0.5 * nn
        self.normal = cr / np.maximum(nn, 1e-15)[:, None]
        self.cent = T.mean(1)
        del T, cr
        self._edges = None
        self._vn = None

    @staticmethod
    def load(path, palette=None, name=None):
        z = np.load(path, allow_pickle=False)
        k = {x.lower(): x for x in z.files}
        V, F, L = z[k["v"]], z[k["f"]], z[k["l"]]
        extra = {x: z[x] for x in z.files if x.lower() not in ("v", "f", "l") and z[x].shape[:1] == (len(F),)}
        pal = palette if isinstance(palette, Palette) else Palette.parse(palette, int(L.max()) + 1)
        return Part(V, F, L, pal, extra, name or Path(path).stem)

    # ---- edges -------------------------------------------------------------------------------------------
    def edges(self):
        """dict: e (m,2) vertex pairs of manifold edges, fa, fb faces, plus counts of open / non-manifold edges and
        the winding check.  Built once."""
        if self._edges is not None:
            return self._edges
        F = self.F; nf = len(F); nv = len(self.V)
        a = F[:, [0, 1, 2]].ravel(); b = F[:, [1, 2, 0]].ravel()
        lo = np.minimum(a, b); hi = np.maximum(a, b); fwd = a < b
        key = lo * nv + hi
        del a, b
        o = np.argsort(key, kind="stable")
        ks = key[o]
        start = np.flatnonzero(np.r_[True, ks[1:] != ks[:-1]])
        cnt = np.diff(np.r_[start, len(ks)])
        two = start[cnt == 2]
        h1, h2 = o[two], o[two + 1]
        fa, fb = h1 // 3, h2 // 3
        wind_bad = int((fwd[h1] == fwd[h2]).sum())
        e = np.stack([lo[h1], hi[h1]], 1)
        self._edges = dict(e=e, fa=fa, fb=fb, n_open=int((cnt == 1).sum()), n_nonman=int((cnt > 2).sum()),
                           wind_bad=wind_bad, n_edges=len(start))
        del key, o, ks, lo, hi, fwd
        return self._edges

    def vertex_normals(self):
        if self._vn is None:
            vn = np.zeros_like(self.V)
            w = (self.normal * self.area[:, None])
            for j in range(3):
                np.add.at(vn, self.F[:, j], w)
            self._vn = vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-15)
        return self._vn

    def same_label_graph(self, weight="dist", mask=None):
        """sparse symmetric face graph over manifold edges whose two faces share a label (and are both in mask)."""
        E = self.edges(); fa, fb = E["fa"], E["fb"]
        m = self.L[fa] == self.L[fb]
        if mask is not None:
            m &= mask[fa] & mask[fb]
        fa, fb = fa[m], fb[m]
        w = np.linalg.norm(self.cent[fa] - self.cent[fb], axis=1) + 1e-9 if weight == "dist" else np.ones(len(fa))
        n = len(self.F)
        return sparse.coo_matrix((np.r_[w, w], (np.r_[fa, fb], np.r_[fb, fa])), shape=(n, n)).tocsr()

    def boundary(self):
        """manifold edges between two different labels: (e (k,2), fa, fb, length)."""
        E = self.edges()
        m = self.L[E["fa"]] != self.L[E["fb"]]
        e = E["e"][m]
        ln = np.linalg.norm(self.V[e[:, 0]] - self.V[e[:, 1]], axis=1)
        return e, E["fa"][m], E["fb"][m], ln

    def lname(self, l):
        l = int(l)
        return self.pal.names[l] if 0 <= l < len(self.pal.names) else f"L{l}"

    def normal_at(self, p, r=0.4):
        idx = self.tree().query_ball_point(p, r)
        if not idx:
            _, j = self.tree().query(p); idx = [j]
        n = (self.normal[idx] * self.area[idx, None]).sum(0)
        return n / max(np.linalg.norm(n), 1e-12)

    def tree(self):
        if not hasattr(self, "_tree"):
            self._tree = cKDTree(self.cent)
        return self._tree


def cluster_findings(fs, radius=1.0):
    """merge findings of the same check+kind within `radius` mm (keep the worst, count the merged ones)."""
    out = []
    by = {}
    for f in fs:
        by.setdefault((f.check, f.kind), []).append(f)
    for key, lst in by.items():
        if len(lst) == 1:
            out += lst; continue
        P = np.array([f.at for f in lst])
        t = cKDTree(P)
        pairs = t.query_pairs(radius, output_type="ndarray")
        n = len(lst)
        g = sparse.coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(n, n)) if len(pairs) else \
            sparse.coo_matrix((n, n))
        nc, lab = sparse.csgraph.connected_components(g, directed=False)
        for c in range(nc):
            mem = [lst[i] for i in np.flatnonzero(lab == c)]
            w = max(mem, key=lambda f: f.severity)
            if len(mem) > 1:
                w.extra = dict(w.extra); w.extra["merged"] = len(mem)
                if "mm2" in w.extra:
                    w.extra["mm2_total"] = round(sum(f.extra.get("mm2", 0) for f in mem), 4)
            out.append(w)
    return out


def components(n, i, j):
    """connected components of an undirected graph given as edge lists."""
    g = sparse.coo_matrix((np.ones(len(i), np.int8), (i, j)), shape=(n, n))
    return sparse.csgraph.connected_components(g, directed=False)


def load_zones(spec):
    """zones: "x,y,z,r;x,y,z,r" or a JSON file of [{"at":[x,y,z],"radius":r}] / circles.json fixtures."""
    if not spec:
        return []
    p = Path(str(spec))
    if p.suffix.lower() == ".json" and p.exists():
        d = json.loads(p.read_text())
        if isinstance(d, dict):
            d = d.get("fixtures", d.get("zones", []))
        return [(np.array(z["at"], float), float(z.get("radius", z.get("r", 1.0)))) for z in d]
    out = []
    for tok in str(spec).split(";"):
        if tok.strip():
            x, y, z, r = map(float, tok.split(","))
            out.append((np.array([x, y, z]), r))
    return out


def in_zones(P, zones):
    P = np.atleast_2d(P)
    m = np.zeros(len(P), bool)
    for c, r in zones:
        m |= np.linalg.norm(P - c, axis=1) <= r
    return m


def spots(findings, radius=1.0, get=lambda f: (f.at, f.check, f.severity, f.fail)):
    """group failing findings of ANY check within `radius` mm into spots; a spot's score = sum over its checks of the
    worst severity of that check, x (1 + 0.5 per extra agreeing check). Returns [(score, [indices], checks)] best first.
    Several independent checks agreeing on one place is the strongest sign of a real defect."""
    idx = [i for i, f in enumerate(findings) if get(f)[3]]
    if not idx:
        return []
    P = np.array([get(findings[i])[0] for i in idx], float)
    pr = cKDTree(P).query_pairs(radius, output_type="ndarray")
    nc, cl = components(len(idx), pr[:, 0] if len(pr) else np.zeros(0, int), pr[:, 1] if len(pr) else np.zeros(0, int))
    out = []
    for c in range(nc):
        mem = [idx[k] for k in np.flatnonzero(cl == c)]
        best = {}
        for i in mem:
            _, ch, sev, _ = get(findings[i])
            best[ch] = max(best.get(ch, 0), sev)
        score = sum(best.values()) * (1 + 0.5 * (len(best) - 1))
        mem.sort(key=lambda i: -get(findings[i])[2])
        out.append((score, mem, sorted(best)))
    out.sort(key=lambda t: -t[0])
    return out
